"""Single DTW production path for the desktop app and CLI."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import wave

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'core'))
from music import _blueprint_name, convert, midi, preview
from orchestration import write_midi

import os
FFMPEG=Path(os.environ['RMS_FFMPEG'])
NODE=Path(os.environ['RMS_NODE'])
JAR=Path(os.environ['MC_JAR'])
JAVA=Path(os.environ['MC_JAVA_BIN'])
ASSETS=JAR.parents[2]/'assets'
def run(args, cwd):
    result = subprocess.run(list(map(str, args)), cwd=cwd, capture_output=True,
                            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    if result.returncode:
        raise RuntimeError(result.stderr.decode('utf8', 'replace')[-1800:])
    return result.stdout

def midi_reference(source, destination):
    """Render pitch, velocity and tempo-aware onsets for the alignment reference."""
    attacks = list(midi(source))
    origin = attacks[0][0]
    rate = 12000
    t = np.arange(4200) / rate
    envelope = np.exp(-10*t) * np.minimum(t*400, 1)
    mix = np.zeros(round((attacks[-1][0]-origin)*rate)+len(t), np.float32)
    for seconds, pitch, _, velocity in attacks:
        start = round((seconds-origin)*rate)
        frequency = 440 * 2**((pitch-69)/12)
        mix[start:start+len(t)] += velocity * envelope * np.sin(2*np.pi*frequency*t)
    with wave.open(str(destination), 'wb') as output:
        output.setparams((1, 2, rate, 0, 'NONE', 'NONE'))
        output.writeframes((mix*(30000/max(1,np.max(abs(mix))))).astype('<i2').tobytes())

def generate_dtw(source, folder, poly=6, status=print, midi_only=False, output_name=None,
                 assets=ASSETS, jar=JAR, java=JAVA, repeat=False, style='wood'):
    source = Path(source).resolve(strict=True)
    folder = Path(folder).resolve()
    blueprint = _blueprint_name(source, folder, output_name)
    folder.parent.mkdir(parents=True, exist_ok=True)
    if folder.exists():
        raise FileExistsError(folder)
    with tempfile.TemporaryDirectory(dir=folder.parent, ignore_cleanup_errors=True) as temp:
        work = Path(temp)
        result = work / 'result'
        result.mkdir()
        alignment = work / '记录'
        alignment.mkdir()
        suffix = source.suffix.lower()
        reference = source
        status('读取乐谱与 DTW 对齐参考…')
        if suffix not in ('.mid','.midi','.mp3','.wav','.json'):
            raise ValueError('支持 MIDI、MP3、WAV 和 JSON')
        events, _ = convert(source, poly)
        if not events:
            raise ValueError('乐谱为空')
        (work/'events.json').write_text(json.dumps(events), encoding='utf8')
        if suffix in ('.mid','.midi'):
            reference = work/'reference.wav'
            midi_reference(source, reference)
        if suffix == '.json':
            # Previously arranged block score, already on the redstone timeline.
            shutil.copyfile(work/'events.json', work/'enhanced.json')
        else:
            run([sys.executable, TOOLS/'arrange.py', FFMPEG, reference], work)
            shutil.copyfile(alignment/'对齐.json', result/'alignment.json')
        score = json.loads((work/'enhanced.json').read_text('utf8'))
        if suffix in ('.mid','.midi'):
            # Keep DTW for melodic voices. Restore only the selected kicks.
            original = dict(events)
            for tick,group in score:
                for i,(_,instrument) in enumerate(original[tick]):
                    if instrument=='basedrum':
                        group[i]=[54,'basedrum']
                group[len(original[tick]):] = [n for n in group[len(original[tick]):] if n[1]!='basedrum']
            (work/'enhanced.json').write_text(json.dumps(score),encoding='utf8')
        write_midi(score,result/'arrangement.mid')
        shutil.copyfile(work/'enhanced.json',result/'score.json')
        if midi_only:
            preview(score,result/'preview.wav')
            run([FFMPEG,'-v','error','-i',result/'preview.wav',result/'preview.mp3'],work)
            message = '已导出 MIDI 和配器试听。'
        else:
            status('生成红石投影并验证两轮播放…')
            stem = work/'layout'
            engine = [NODE,TOOLS/'engine.mjs',work/'enhanced.json',stem]
            size = int(run(engine+['measure'],work))
            target = 14 if size <= 160 else max(18,min(43,round((size*12)**(1/3))))
            widths = sorted(range(14 if size <= 160 else 18,44),key=lambda w:abs(w-target))
            # Try the narrowest 12-deck wing layout before wider candidates.
            compact = (size+103)//104+3
            if size>400 and compact in widths and compact>=target-4:
                widths.remove(compact)
                widths.insert(0,compact)
            layouts = []
            layouts.extend(('studio',w) for w in widths)
            if size>400:
                layouts.extend(('plain',w) for w in widths)
            failure = '曲目超过单张投影容量'
            for mode,width in layouts:
                status(f'验证中心控制室布局 · 排宽 {width}')
                try:
                    meta = json.loads(run(engine+['studio' if mode=='plain' else mode,width,1,'repeat' if repeat else 'once',style,mode],work).splitlines()[-1])
                    if not meta['seat'] or max(meta['size']) > 50:
                        failure = '单边超过 50 格'
                        continue
                    run([NODE,ROOT/'core/check26.mjs',stem,jar,java],ROOT/"core")
                    run([NODE,ROOT/'core/audit26.mjs',stem,work/'enhanced.json'],work)
                    break
                except RuntimeError as exc:
                    failure = str(exc)
            else:
                raise ValueError('投影未通过验证。'+failure)
            report = json.loads((work/'layout_report.json').read_text('utf8'))
            report.update(schematic=blueprint,pipeline='dtw',layout=meta["mode"])
            shutil.copyfile(work/'layout.litematic',result/report['schematic'])
            (result/'music_report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
            run([sys.executable,TOOLS/'preview.py',FFMPEG,assets,stem,result/'preview.mp3',Path(blueprint).stem],work)
            run([FFMPEG,'-v','error','-i',result/'preview.mp3',result/'preview.wav'],work)
            shutil.copyfile(work/'layout_view.json',result/'blocks_view.json')
            message = '完整投影与事件试听已生成，两轮播放验证通过。'
        result.rename(folder)
    return folder,message

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('source',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--assets',type=Path,default=ASSETS)
    parser.add_argument('--jar',type=Path,default=JAR)
    parser.add_argument('--java',type=Path,default=JAVA)
    args=parser.parse_args()
    print(generate_dtw(args.source,args.output,assets=args.assets,jar=args.jar,java=args.java))
