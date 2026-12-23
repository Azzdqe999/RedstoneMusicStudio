import sys, os, subprocess as sp, json, struct, math, tempfile, shutil, time, threading, queue
from pathlib import Path
import numpy as np
from orchestration import arrange,write_midi
ROOT=Path(__file__).resolve().parent
FF=Path(os.environ['RMS_FFMPEG'])
NODE=os.environ['RMS_NODE']
JAR=os.environ['MC_JAR']
JAVA=os.environ['MC_JAVA_BIN']
def run(args,timeout=90):
 p=sp.run(args,cwd=ROOT,capture_output=True,creationflags=0x08000000,timeout=timeout)
 if p.returncode: raise RuntimeError((p.stderr or p.stdout).decode('utf8','replace')[-1200:])
 return p.stdout
def midi(f):
 data=f.read_bytes()
 if data[:4]!=b'MThd':raise ValueError('缺少 MIDI 文件头')
 header,fmt,tracks,ppq=struct.unpack_from('>IHHH',data,4)
 if fmt>1 or not 0<ppq<32768:raise ValueError('支持 MIDI 0/1 格式，需使用 PPQ 节拍')
 pos=8+header;events=[]
 for track in range(tracks):
  if data[pos:pos+4]!=b'MTrk':raise ValueError('音轨格式错误')
  size=int.from_bytes(data[pos+4:pos+8],'big');pos+=8
  b=data[pos:pos+size];pos+=size;i=tick=status=0
  def var():
   nonlocal i
   n=0
   for j in range(4):
    v=b[i];i+=1;n=n*128+(v&127)
    if v<128:return n
   raise ValueError('MIDI 变长整数错误')
  while i<len(b):
   tick+=var()
   if b[i]>=128:status=b[i];i+=1
   if status==255:
    meta=b[i];i+=1;n=var()
    if meta==81:events.append((tick,0,int.from_bytes(b[i:i+n],'big'),0,0))
    i+=n
   elif status in (240,247):
    n=var();i+=n
   elif 128<=status<240:
    k=status>>4;c=status&15;n=1 if k in (12,13) else 2
    if k==12:events.append((tick,1,c,b[i],0))
    if k==9 and b[i+1]:events.append((tick,2,c,b[i],b[i+1]))
    i+=n
   else:raise ValueError('未知 MIDI 消息')
 tempo=500000;last=0;sec=0;patch=[0]*16
 for t,k,c,m,v in sorted(events,key=lambda e:e[:2]):
  sec+=(t-last)*tempo/ppq/1e6;last=t
  if k==0:tempo=c
  elif k==1:patch[c]=m
  else:
   sound=['harp','xylophone','pling','guitar','bass','guitar','pling','pling','flute','flute','pling','bell','guitar','chime','basedrum','click'][patch[c]//8]
   if c==9:sound='basedrum' if m<40 else 'click'
   yield sec,m,sound,v
def audio(f,poly):
 wave=np.frombuffer(run([str(FF),'-v','error','-nostdin','-i',str(f),'-ac','1','-ar','12000','-f','f32le','-']),dtype='<f4')
 if len(wave)<1200:raise ValueError('音频过短')
 frames=np.lib.stride_tricks.sliding_window_view(np.pad(wave,1200),2400)[::1200]
 window=np.hanning(2400);old=0;history={};pending=[];fired={}
 gate=np.max(np.abs(wave))*.012
 for j,frame in enumerate(frames):
  rms=np.sqrt(np.mean(frame*frame))
  if rms<=gate:
   history.clear();old=0;pending=[];continue
  spec=abs(np.fft.rfft(frame*window,8192))
  peaks=np.where((spec[1:-1]>spec[:-2])&(spec[1:-1]>=spec[2:]))[0]+1
  peaks=peaks[(peaks>36)&(peaks<1250)]
  chosen={}
  for p in sorted(peaks,key=lambda x:-spec[x]):
   # Interpolate spectral peaks to reduce low-register semitone jitter.
   l,c,r=spec[p-1:p+2]
   delta=.5*(l-r)/min(-1e-12,l-2*c+r)
   m=round(69+12*math.log2((p+delta)*12000/8192/440))
   if chosen and spec[p]<.32*max(chosen.values()):break
   if any(abs(m-q)<2 or m-q in (12,19,24,28) for q in chosen):continue
   chosen[m]=spec[p]
   if len(chosen)>=poly:break
  # Keep isolated strong attacks, require confirmation for weaker partials.
  for at,m,v in pending:
   if m in chosen:
    yield at/10,m,'harp',float(v)
  pending=[]
  for m,v in chosen.items():
   last,amp=history.get(m,(-100,0))
   fresh=j-last>=3
   attack=j-last==1 and v>2.05*amp and rms>1.18*old
   if j-fired.get(m,-5)>=2 and (fresh or attack or (j-last==2 and v>1.35*amp)):
    fired[m]=j
    if v>=.54*max(chosen.values()) or rms>1.65*old:
     yield j/10,m,'harp',float(v)
    else:pending.append((j,m,v))
   history[m]=(j,v)
  old=rms
def melodic_input(f):
 # Keep pitches out of the drum channel. Retain at most one kick per 0.8 s.
 last = -1
 events = list(midi(f))
 for index,(sec,pitch,voice,velocity) in enumerate(events):
  if voice in ('click','basedrum'):
   if index not in (0,len(events)-1) and (pitch not in (35,36) or sec-last<.8):continue
   last=sec
   yield sec,54,'basedrum',1
  else:
   yield sec,pitch,voice,velocity

def convert(f,poly=3):
 if f.suffix.lower()=='.json':return json.loads(f.read_text('utf8')),0
 grouped={};total=0
 for s,m,i,v in (melodic_input(f) if f.suffix.lower() in ('.mid','.midi') else audio(f,poly)):
  total+=1
  if s>3600:raise ValueError('时长超出处理范围')
  bucket=grouped.setdefault(round(s*10),{})
  bucket[m,i]=max(v,bucket.get((m,i),0))
 if not grouped:raise ValueError('没有检测到有效音符')
 score=[]
 for t,notes in sorted(grouped.items()):
  order=sorted(notes,key=notes.get,reverse=True)
  if len(order)>poly and poly>=2:
   melody=[n for n in order if n[1]!='basedrum'] or order
   order=list(dict.fromkeys([max(melody),min(melody)]+order))
  score.append([t-min(grouped),order[:poly]])
 return score,total-sum(len(n) for t,n in score)

def preview(score,out):
 import wave
 sr=16000
 buf=np.zeros((score[-1][0]+10)*1600,dtype=np.float32)
 t=np.arange(14400)/sr
 cache={}
 for tick,notes in score:
  for m,i in notes:
   while m<54:m+=12
   while m>78:m-=12
   k=(m,i)
   if k not in cache:
    f=440*2**((m-69)/12+{'bass':-2,'guitar':-1,'flute':1,'chime':2,'bell':2,'xylophone':2}.get(i,0))
    if i in ('basedrum','click'):
     sound=np.sin(2*np.pi*80*t) if i=='basedrum' else np.random.default_rng(1).normal(0,.45,len(t))
     a=28
    else:
     sound=np.sin(2*np.pi*f*t)+.2*np.sin(4*np.pi*f*t)
     a=4 if i in ('pling','bell','chime') else 7
    cache[k]=(sound*np.minimum(1,t*500)*np.exp(-a*t)).astype('f')
   buf[tick*1600:tick*1600+len(t)]+=cache[k]
 with wave.open(str(out),'wb') as w:
  w.setparams((1,2,sr,0,'NONE','NONE'))
  w.writeframes((buf*(29000/max(.01,np.max(abs(buf))))).astype('<i2').tobytes())
def _blueprint_name(source, folder, output_name=None):
    stem = (output_name or source.stem).strip()
    if stem.lower().endswith('.litematic'):
        stem = stem[:-len(".litematic")]
    stem = stem.rstrip('. ')
    if not stem or Path(stem).is_reserved() or any(c in '<>:"/\\|?*' or ord(c)<32 for c in stem):
        raise ValueError('请输入有效的 Windows 文件名')
    candidate = folder / (stem+'.litematic')
    index = 2
    while candidate.exists():
        candidate = folder / f'{stem}_{index}.litematic'
        index += 1
    return candidate.name

def generate(f, poly=6, status=print, prefer_loop=False, smart=True, midi_only=False, output_name=None, room_style='wood'):
    from uuid import uuid4
    if str(ROOT.parent) not in sys.path:
        sys.path.insert(0, str(ROOT.parent))
    from tools.legacy.pipeline import generate_dtw
    source = Path(f)
    folder = ROOT.parent / 'exports' / (source.stem[:32] + '_' + uuid4().hex[:12])
    return generate_dtw(source, folder, poly, status, midi_only, output_name, repeat=prefer_loop, style=room_style)
