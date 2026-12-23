"""Stage verified Windows x64 dependencies locally. No global package installation."""
from pathlib import Path
import hashlib, json, shutil, subprocess, sys, urllib.request, zipfile

ROOT=Path(__file__).resolve().parent
R=ROOT/'runtime'
CACHE=ROOT/'var'/'downloads'
CACHE.mkdir(parents=True,exist_ok=True)
PY=R/'Python'
SITE=PY/'Lib'/'site-packages'
DEPS=json.loads((ROOT/'packages.json').read_text('utf8'))

def matches(p,digest):
    if not p.is_file():return False
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()==digest

def get(name):
    url,digest=DEPS[name]
    p=CACHE/name
    print('Preparing',name,flush=True)
    if not matches(p,digest):
        with urllib.request.urlopen(url,timeout=120) as r,p.open('wb') as f:
            shutil.copyfileobj(r,f)
    if not matches(p,digest):raise ValueError('SHA256 mismatch: '+name)
    return p

def install():
    (R/'bin').mkdir(parents=True,exist_ok=True)
    SITE.mkdir(parents=True,exist_ok=True)
    for name in ('shiboken6','numpy','PySide6-Essentials','PySide6-Addons','imageio-ffmpeg','node','jdk'):
        p=get(name)
        if name=='node':
            shutil.copyfile(p,R/'bin/node.exe')
            continue
        with zipfile.ZipFile(p) as archive:
            for entry in archive.infolist():
                if entry.is_dir():continue
                rel=Path(entry.filename)
                if rel.anchor or '..' in rel.parts:raise ValueError('Unsafe archive entry')
                dest=SITE/rel
                if name=='jdk':
                    dest=R/'jdk'/Path(*rel.parts[1:])
                elif name=='imageio-ffmpeg' and rel.name.endswith('.exe'):
                    dest=R/'bin/ffmpeg.exe'
                elif name.startswith('PySide6') and rel.parts[0]=='PySide6':
                    if rel.parts[1]=='plugins':
                        if rel.parts[2] not in ('platforms','styles','imageformats','tls') and rel.name!='windowsmediaplugin.dll':continue
                    elif rel.name not in ('QtCore.pyd','QtGui.pyd','QtWidgets.pyd','QtNetwork.pyd','QtMultimedia.pyd',
                                          'Qt6Core.dll','Qt6Gui.dll','Qt6Widgets.dll','Qt6Network.dll','Qt6Multimedia.dll') and not rel.name.startswith(('pyside','msvcp','vcruntime','concrt','_')):continue
                dest.parent.mkdir(parents=True,exist_ok=True)
                with archive.open(entry) as src,dest.open('wb') as dst:shutil.copyfileobj(src,dst)
    (PY/'python312._pth').write_text('python312.zip\n.\nLib/site-packages\n','ascii')
    subprocess.run([sys.executable,'-c','import numpy; from PySide6.QtWidgets import QApplication; from PySide6.QtMultimedia import QMediaPlayer'],check=True)
    for exe in ['bin/node.exe','bin/ffmpeg.exe','jdk/bin/javac.exe']:
        subprocess.run([R/exe,'--version' if 'node' in exe else '-version'],check=True,stdout=subprocess.DEVNULL)
    (R/'ready-1.1').write_text('ok','ascii')
    for key,(_,digest) in DEPS.items():
        if matches(CACHE/key,digest):(CACHE/key).unlink()

if __name__=='__main__':install()
