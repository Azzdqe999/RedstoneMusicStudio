"""Bootstrap the local app without changing the system environment."""
import os,sys,json,shutil,subprocess
from pathlib import Path
from PySide6.QtWidgets import QApplication,QFileDialog,QMessageBox

BASE=Path(__file__).resolve().parent
RUNTIME=BASE/'runtime'
VAR=BASE/'var'
VAR.mkdir(exist_ok=True)
(BASE/'exports').mkdir(exist_ok=True)
CONFIG=VAR/'paths.json'
app=QApplication([])

def valid(p):
    if not p.is_file() or len(p.parents)<3:return False
    root=p.parents[2]
    try:
        meta=json.loads(p.with_suffix('.json').read_text('utf8'))
        return ('26.1.2' in str(meta.get('id',''))+' '+str(meta.get('inheritsFrom',''))+' '+p.name
                and meta.get('libraries') and (root/'libraries').is_dir()
                and (root/'assets/indexes/30.json').is_file())
    except (ValueError,AttributeError,OSError):return False

def jars(root):
    if root.name=='versions':root=root.parent
    if root.is_file():
        yield root
        return
    for pattern in ('26.1.2*.jar','versions/26.1.2*/*.jar','*/26.1.2*.jar','.minecraft/versions/26.1.2*/*.jar',
                    'versions/*/.minecraft/versions/26.1.2*/*.jar','versions/*/*.jar'):
        yield from root.glob(pattern)

def detect():
    if '--configure' not in sys.argv:
        if CONFIG.is_file():
            try:
                jar=Path(json.loads(CONFIG.read_text('utf8'))['MC_JAR'])
                if valid(jar):return jar
            except (ValueError,TypeError,KeyError,OSError):pass
        roots=[Path(os.environ.get('APPDATA',str(Path.home())))/'.minecraft',BASE.parent,BASE.parent/'.minecraft']
        if os.getenv('MC_JAR'):roots.insert(0,Path(os.environ['MC_JAR']))
        for drive in 'DECFGH':
            roots.extend(Path(drive+':/'+path) for path in ['.mc/.minecraft','.minecraft','Minecraft/.minecraft'])
        for root in roots:
            for jar in jars(root):
                if valid(jar):return jar
    if '--check' in sys.argv:raise RuntimeError('Minecraft Java 26.1.2 not detected')
    while True:
        directory=QFileDialog.getExistingDirectory(None,'选择已启动过的 Minecraft 26.1.2 游戏目录（.minecraft 或版本文件夹）')
        if not directory:raise SystemExit()
        for jar in jars(Path(directory)):
            if valid(jar):return jar
        QMessageBox.warning(None,'未找到游戏资源','请先运行一次 Java 版 26.1.2，再选择含 versions、libraries、assets 的目录。')

def main():
    java=RUNTIME/'jdk/bin/javac.exe'
    node=RUNTIME/'bin/node.exe'
    ffmpeg=RUNTIME/'bin/ffmpeg.exe'
    if not java.is_file():java=Path(shutil.which('javac') or 'javac.exe')
    if not node.is_file():node=Path(shutil.which('node') or 'node.exe')
    if not ffmpeg.is_file():ffmpeg=Path(shutil.which('ffmpeg') or 'ffmpeg.exe')
    for file in [java,java.with_name('java.exe'),node,ffmpeg]:
        if not file.is_file():raise FileNotFoundError('运行环境不完整，请重新解压。缺少 '+file.name)
    jar=detect().resolve()
    CONFIG.write_text(json.dumps({'MC_JAR':str(jar)},ensure_ascii=False),'utf8')
    os.environ.update(MC_JAR=str(jar),MC_JAVA_BIN=str(java.parent),RMS_FFMPEG=str(ffmpeg),RMS_NODE=str(node))
    if '--check' in sys.argv:
        print('Environment OK')
        return
    subprocess.Popen([sys.executable,str(BASE/'app/desktop.py')],cwd=BASE)

if __name__=='__main__':
    try:main()
    except Exception as e:
        if '--check' in sys.argv:raise
        QMessageBox.critical(None,'启动失败',str(e))
        sys.exit(1)
