"""Collect machine-specific paths and pass them only to the launched process."""
import json, os, sys, shutil, subprocess, hashlib, urllib.request
from pathlib import Path
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

BASE = Path(__file__).resolve().parent
VAR = BASE/'var'
VAR.mkdir(exist_ok=True)
(BASE/'exports').mkdir(exist_ok=True)
config=VAR/'paths.json'
app=QApplication([])
try:
    saved=json.loads(config.read_text('utf8')) if config.exists() else {}
except ValueError:
    saved={}
if '--configure' in sys.argv:
    saved={}

def require(key,label,candidates,valid,pattern):
    for candidate in [saved.get(key),*candidates]:
        if candidate and valid(Path(candidate)):
            return str(Path(candidate).resolve())
    while True:
        value,_=QFileDialog.getOpenFileName(None,label,str(Path.home()),pattern)
        if not value:sys.exit(0)
        if valid(Path(value)):return str(Path(value).resolve())
        QMessageBox.warning(None,'文件不匹配',label+'\n请检查安装是否完整。')

def game(p):
    if not p.is_file() or not p.with_suffix('.json').is_file():return False
    root=p.parents[2] if len(p.parents)>2 else p.parent
    if not (root/'libraries').is_dir() or not (root/'assets/indexes/30.json').is_file():return False
    try:
        data=json.loads(p.with_suffix('.json').read_text('utf8'))
        return '26.1.2' in (str(data.get('id',''))+' '+str(data.get('inheritsFrom',''))+' '+p.name) and bool(data.get('libraries'))
    except (ValueError,OSError):return False

mc=Path(os.environ.get('APPDATA',str(Path.home())))/'.minecraft'
settings={}
settings['MC_JAR']=require('MC_JAR','选择已启动过的 Minecraft Java 26.1.2 客户端 JAR，需有同名 JSON 和本地资源',
    [os.getenv('MC_JAR'),mc/'versions/26.1.2/26.1.2.jar'],game,'Java (*.jar)')
settings['MC_JAVA_BIN']=str(Path(require('JAVAC','选择 JDK 25 的 bin/javac.exe',
    [Path(saved.get('MC_JAVA_BIN','.'))/'javac.exe',Path(os.getenv('JAVA_HOME','.'))/'bin/javac.exe',shutil.which('javac')],
    lambda p:p.is_file() and (p.parent/'java.exe').is_file(),'javac.exe (javac.exe)')).parent)
for key,name in [('RMS_NODE','node.exe'),('RMS_FFMPEG','ffmpeg.exe')]:
    settings[key]=require(key,'选择 '+name,[BASE/'runtime/bin'/name,shutil.which(name)],lambda p:p.is_file(),name+' ('+name+')')
config.write_text(json.dumps(settings,ensure_ascii=False,indent=2),'utf8')
os.environ.update(settings)
renderer=VAR/'tuff_dda_render.exe'
if not renderer.exists() and not (VAR/'skip-renderer').exists():
    if QMessageBox.question(None,'三维预览','从 GitHub 下载 Tuff v1.0.0（约 2.7 MB）并验证 SHA-256？\n可选，拒绝后仍可使用生成和材料清单。')==QMessageBox.Yes:
        try:
            with urllib.request.urlopen('https://github.com/Melationin/Tuff-DDA-Renderer/releases/download/v1.0.0/tuff_dda_render.exe',timeout=30) as response:
                blob=response.read(4000000)
            if hashlib.sha256(blob).hexdigest()!='68aa259272f7d0faa7ef187a355d34f81d893382bc8dc21d5663c8bdd2a30ff0':
                raise ValueError('下载校验失败')
            renderer.write_bytes(blob)
        except (OSError,ValueError) as err:
            QMessageBox.warning(None,'渲染器未安装',str(err))
    else:(VAR/'skip-renderer').touch()
if '--check' in sys.argv:
    print('Environment OK')
else:
    subprocess.Popen([sys.executable,str(BASE/'app/desktop.py')],cwd=BASE)
