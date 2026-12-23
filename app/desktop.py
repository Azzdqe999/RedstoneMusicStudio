import sys, json, os, subprocess, shutil, hashlib
from pathlib import Path
from datetime import datetime

APP=Path(__file__).resolve().parent
ROOT=APP.parent
VAR=ROOT/'var'
EXPORTS=ROOT/'exports'
sys.path.insert(0,str(VAR/'qt'))
from PySide6.QtCore import Qt,QUrl,QThread,Signal,QSettings,QTimer
from PySide6.QtGui import QPixmap,QDesktopServices
from PySide6.QtWidgets import (QApplication,QFrame,QWidget,QLabel,QPushButton,QHBoxLayout,
    QVBoxLayout,QLineEdit,QCheckBox,QSlider,QFileDialog,QButtonGroup,
    QDialog,QListWidget,QListWidgetItem,QProgressBar)
os.environ.setdefault('QT_MEDIA_BACKEND','windows')
from PySide6.QtMultimedia import QMediaPlayer,QAudioOutput

if str(APP) not in sys.path:sys.path.insert(0,str(APP))
from workbench import Inspector, Render

STYLES={'wood':'原木','quartz':'石英','deepslate':'深板岩'}
AUDIO={'.mp3','.wav'}
TYPES=AUDIO|{'.mid','.midi','.json'}

def clock(ms):
    seconds=max(0,int(ms/1000))
    return f'{seconds//60:02d}:{seconds%60:02d}'

def load_result(folder):
    report=folder/'music_report.json'
    if not (folder/'preview.mp3').is_file():return None
    if not report.is_file():
        return {} if (folder/'arrangement.mid').is_file() else None
    try:
        data=json.loads(report.read_text('utf8'))
        name=data['schematic']
        if not isinstance(name,str) or Path(name).name!=name or not name.lower().endswith('.litematic') or not (folder/name).is_file():return None
        if not isinstance(data['size'],list) or len(data['size'])!=3 or not isinstance(data['ticks'],int):return None
        return data
    except (KeyError,TypeError,ValueError,OSError):return None

def verified(data,folder):
    rounds=data.get('rounds')
    if not isinstance(rounds,list) or len(rounds)!=2:return False
    fields=('wrongTimingPitchOrInstrument','wrongPosition','placementErrors','unrestoredBlocks')
    if not all(isinstance(r,dict) and r.get('pass')==i and r.get('notes')==data.get('notes')
               and all(r.get(k)==0 for k in fields) for i,r in enumerate(rounds,1)):return False
    try:return hashlib.sha256((folder/data['schematic']).read_bytes()).hexdigest()==data.get('sha256')
    except OSError:return False

def export_copy(source,dest,expected=None):
    if expected and hashlib.sha256(source.read_bytes()).hexdigest()!=expected:
        raise ValueError('投影与验证报告不匹配，已停止导出。')
    for i in range(1,10000):
        p=dest/(source.name if i==1 else f'{source.stem}_{i}{source.suffix}')
        try:
            with p.open('xb') as out:
                try:
                    with source.open('rb') as f:shutil.copyfileobj(f,out)
                except Exception:
                    out.close()
                    p.unlink(missing_ok=True)
                    raise
            return p
        except FileExistsError:continue
    raise ValueError('同名文件过多，请更换目录')

class Job(QThread):
    status=Signal(str)
    result=Signal(str,str)
    def __init__(self,args):
        super().__init__()
        self.args=args

    def run(self):
        err='生成进程异常退出，详情见日志'
        self.log=VAR/('job-'+datetime.now().strftime('%Y%m%d-%H%M%S')+'.log')
        folder=''
        try:
            with self.log.open('w',encoding='utf8') as log:
                with subprocess.Popen([str(Path(sys.executable).with_name('python.exe')),'-u',str(APP/'worker.py'),*self.args],
                     cwd=ROOT,env=dict(os.environ,PYTHONUTF8='1'),stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,
                     stderr=log,creationflags=subprocess.CREATE_NO_WINDOW,text=True,encoding='utf8',errors='replace') as proc:
                    for line in proc.stdout:
                        try:event=json.loads(line)
                        except ValueError:continue
                        if not isinstance(event,dict):continue
                        if 'status' in event:self.status.emit(event['status'])
                        if 'error' in event:err=event['error']
                        if 'folder' in event:folder=event['folder']
                    if proc.wait()!=0:folder=''
        except Exception as e:err=str(e)
        self.result.emit(folder,err)

CSS="""
QWidget{background:#101216;color:#efeff3;font:14px "Microsoft YaHei UI"}
QFrame#card{background:#191c22;border:1px solid #2a2e36;border-radius:16px}
QLabel,QCheckBox{background:transparent}
QLabel#title{font-size:23px;font-weight:700}
QLabel#sub{font-size:16px;font-weight:600}
QLabel#dim{color:#a3adbc;font-size:13px}
QLabel#brand{color:#ff7867;font-weight:bold;font-size:18px}
QPushButton,QLineEdit,QListWidget{background:#242832;border:1px solid #333945;border-radius:8px;padding:9px 13px}
QLineEdit{background:#12151a;selection-background-color:#bd4437}
QPushButton:hover{background:#343946}
QPushButton:checked{color:#ff9480;background:#402523;border-color:#d35d4d}
QPushButton#primary{background:#e85946;color:white;font-weight:600;border:none;padding:13px}
QPushButton#primary:hover{background:#fa6854}
QPushButton#drop{border:1px dashed #59616e;background:#15181e;padding:14px;color:#d4dae4}
QPushButton#drop:hover{border-color:#fc765e}
QPushButton:disabled,QPushButton#primary:disabled{color:#858c99;background:#20242c}
QCheckBox::indicator{width:17px;height:17px;border-radius:5px;border:1px solid #67707b}
QCheckBox::indicator:checked{background:#f86d55;border:4px solid #66342e;width:11px;height:11px}
QSlider::groove:horizontal{height:5px;border-radius:2px;background:#363c47}
QSlider::sub-page:horizontal{background:#ff735d}
QSlider::handle:horizontal{width:13px;margin:-5px 0;border-radius:6px;background:#fff}
QListWidget::item{padding:10px;border-bottom:1px solid #363c47}
QListWidget::item:selected{background:#57332c}
QProgressBar{background:#252830;border:0}
QProgressBar::chunk{background:#ff735d}
"""

def row(layout):
    r=QHBoxLayout()
    r.setSpacing(10)
    layout.addLayout(r)
    return r

def label(layout,text,kind='dim',stretch=0):
    w=QLabel(text)
    w.setTextFormat(Qt.PlainText)
    w.setObjectName(kind)
    layout.addWidget(w,stretch)
    return w

def button(layout,text,fn,kind='',stretch=0):
    w=QPushButton(text)
    w.setObjectName(kind)
    w.setCursor(Qt.PointingHandCursor)
    w.clicked.connect(lambda checked=False:fn())
    layout.addWidget(w,stretch)
    return w

def card(layout):
    w=QFrame()
    w.setObjectName('card')
    layout.addWidget(w,1)
    box=QVBoxLayout(w)
    box.setContentsMargins(22,20,22,20)
    box.setSpacing(12)
    return box

class Window(QWidget):
    def __init__(self):
        super().__init__()
        VAR.mkdir(exist_ok=True)
        self.cfg=QSettings(str(VAR/'desktop.ini'),QSettings.IniFormat)
        self.job=self.folder=self.source=None
        self.tracks={}
        self.setWindowTitle('红石乐匣  ·  辞音阁')
        screen=self.screen().availableGeometry()
        self.resize(min(1040,screen.width()-24),min(710,screen.height()-65))
        self.setAcceptDrops(True)
        self.compact=screen.height()<760
        v=QVBoxLayout(self)
        v.setContentsMargins(26,20,26,20)
        v.setSpacing(8 if self.compact else 16)
        top=row(v)
        label(top,'◆','brand')
        label(top,'红石乐匣','title')
        label(top,'   辞音阁    /    JAVA  26.1.2')
        top.addStretch()
        self.history_btn=button(top,'作品历史',self.history)
        button(top,'导出目录',self.directory)

        content=row(v)
        content.setSpacing(16)
        left=card(content)
        label(left,'创建作品','sub')
        self.pick=button(left,'＋   拖入音乐，或点击选择文件\nMP3    MIDI    WAV    JSON',self.browse,'drop')
        self.pick.setMinimumHeight(78)
        label(left,'投影名称')
        self.name=QLineEdit()
        self.name.setAcceptDrops(False)
        self.name.setPlaceholderText('默认使用音乐文件名')
        left.addWidget(self.name)
        label(left,'控制室风格')
        styles=row(left)
        self.group=QButtonGroup(self)
        self.styles={}
        for k,title in STYLES.items():
            b=button(styles,title,lambda key=k:self.show_style(key),stretch=1)
            b.setCheckable(True)
            self.group.addButton(b)
            self.styles[k]=b
        self.repeat=QCheckBox('重复播放')
        self.repeat.setChecked(self.cfg.value('repeat',False,type=bool))
        self.repeat.toggled.connect(lambda x:self.cfg.setValue('repeat',x))
        left.addWidget(self.repeat)
        label(left,'启用后生成循环拉杆。抬起循环，扳下后本轮播完即停。').setWordWrap(True)
        left.addStretch()
        self.go=button(left,'生成并验证投影',lambda:self.start(False),'primary')
        self.audio=button(left,'仅导出 MIDI 与试听',lambda:self.start(True))
        self.controls=[self.history_btn,self.pick,self.name,self.repeat,self.go,self.audio,*self.styles.values()]
        right=card(content)
        head=row(right)
        self.heading=label(head,'控制室预览','sub',1)
        self.caption=label(head,'')
        self.pic=QLabel()
        self.pic.setAlignment(Qt.AlignCenter)
        self.pic.setMinimumSize(270,135)
        if self.compact:
            left.setSpacing(6);right.setSpacing(6)
            left.setContentsMargins(14,10,14,10);right.setContentsMargins(14,10,14,10)
        right.addWidget(self.pic)
        self.renderer=Render(self)
        self.renderer.ready.connect(self.thumbnail)
        self.renderer.failed.connect(self.pic.setText)
        inspect=row(right)
        self.viewer=button(inspect,'三维预览',lambda:self.inspect(0),stretch=1)
        self.supplies=button(inspect,'生存材料',lambda:self.inspect(1),stretch=1)
        self.title=label(right,'等待导入音乐','sub')
        self.details=label(right,'生成后可查看投影尺寸、音符数和验证结果。')
        self.details.setWordWrap(True)
        self.verify=label(right,'')
        self.verify.setStyleSheet('color:#79d6b0')
        right.addStretch()
        links=row(right)
        self.open_btn=button(links,'打开作品目录',lambda:self.open(self.folder),stretch=1)
        self.report=button(links,'查看报告',lambda:self.open(self.folder/'music_report.json'))
        self.copy=button(right,'导出投影',self.export,'primary')
        self.copy.setToolTip(self.cfg.value('dest','首次导出时选择目录'))
        self.show_style(self.cfg.value('style','wood'))
        status=row(v)
        self.status=label(status,'就绪   ·   本机处理，文件不会上传',stretch=1)
        self.status.setWordWrap(True)
        self.bar=QProgressBar()
        self.bar.setRange(0,0)
        self.bar.setFixedSize(150,5)
        status.addWidget(self.bar)
        self.bar.hide()
        self.log_btn=button(status,'打开日志',lambda:self.open(self.job.log))
        self.log_btn.hide()
        self.player=QMediaPlayer(self)
        self.output=QAudioOutput(self)
        self.player.setAudioOutput(self.output)
        player=row(v)
        self.play=button(player,'播放',self.toggle)
        self.time=label(player,'00:00 / 00:00')
        self.seek=QSlider(Qt.Horizontal)
        self.seek.setRange(0,0)
        self.seek.sliderMoved.connect(self.player.setPosition)
        self.seek.valueChanged.connect(lambda ms:self.player.setPosition(ms) if abs(ms-self.player.position())>500 else None)
        self.seek.sliderReleased.connect(lambda:self.player.setPosition(self.seek.value()))
        player.addWidget(self.seek,1)
        self.trackbuttons={}
        for key in ('原曲','试听'):
            b=button(player,key,lambda t=key:self.switch(t))
            b.setCheckable(True)
            self.trackbuttons[key]=b
        label(player,'音量')
        volume=QSlider(Qt.Horizontal)
        volume.setRange(0,100)
        volume.setFixedWidth(90)
        volume.valueChanged.connect(self.volume)
        volume.setValue(self.cfg.value('volume',65,type=int))
        self.volume(volume.value())
        player.addWidget(volume)
        self.player.positionChanged.connect(self.position)
        self.player.durationChanged.connect(self.duration)
        self.player.mediaStatusChanged.connect(self.loaded)
        self.player.playbackStateChanged.connect(lambda state:self.play.setText('暂停' if self.playing() else '播放'))
        self.player.errorOccurred.connect(lambda *args:self.status.setText('音频无法播放，请检查文件或音频设备。'))
        self.clear_result()
        self.reset_audio()
        self.busy(False)

    def short(self,widget,text,width=340):
        widget.setToolTip(text)
        widget.setText(widget.fontMetrics().elidedText(text,Qt.ElideMiddle,width))

    def show_style(self,key,save=True):
        key=key if key in STYLES else 'wood'
        if save:
            self.styles[key].setChecked(True)
            self.cfg.setValue('style',key)
            if self.folder:
                self.clear_result()
                self.reset_audio(self.source)
                self.status.setText('已切换风格，原作品保留在历史中。')
                return
        self.caption.setText(STYLES[key]+'  ·  风格示意')
        self.pic.setPixmap(QPixmap(str(APP/(key+'.png'))).scaled(300 if self.compact else 410,150 if self.compact else 205,Qt.KeepAspectRatio,Qt.SmoothTransformation))
        self.heading.setText('控制室预览' if not self.folder or save else '作品记录')

    def busy(self,on):
        self.bar.setVisible(on)
        for w in self.controls:w.setEnabled(not on)
        self.go.setEnabled(not on and bool(self.source))
        self.audio.setEnabled(self.go.isEnabled())
        self.setAcceptDrops(not on)

    def open(self,path):
        if not path or not path.exists() or not QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))):
            self.status.setText('无法打开，请确认文件仍然存在。')

    def inspect(self,tab):
        if not self.folder or not self.data:return
        if not self.matches():
            self.status.setText('投影与报告不匹配，请重新载入作品。')
            return
        viewer=Inspector(self,self.folder,self.data,self.cfg,tab)
        try:viewer.exec()
        finally:
            viewer.done_dialog()
            viewer.deleteLater()

    def matches(self):
        try:
            path=self.folder/self.data['schematic']
            return hashlib.sha256(path.read_bytes()).hexdigest()==self.data.get('sha256')
        except OSError:return False

    def thumbnail(self,pic):
        self.pic.setPixmap(pic.scaled(300 if self.compact else 380,150 if self.compact else 190,Qt.KeepAspectRatio,Qt.SmoothTransformation))
        self.caption.setText(STYLES.get(self.data.get('style'),'投影')+'  ·  实际渲染')

    def browse(self):
        f,_=QFileDialog.getOpenFileName(self,'选择音乐',self.cfg.value('last',''),'音乐文件 (*.mp3 *.mid *.midi *.wav *.json)')
        if f:self.choose(Path(f))

    def dragEnterEvent(self,e):
        urls=e.mimeData().urls()
        if len(urls)==1 and Path(urls[0].toLocalFile()).suffix.lower() in TYPES:e.acceptProposedAction()

    def dropEvent(self,e):
        if not self.pick.isEnabled():return
        self.choose(Path(e.mimeData().urls()[0].toLocalFile()))
        e.acceptProposedAction()

    def choose(self,f):
        if not f.is_file() or f.suffix.lower() not in TYPES:
            self.status.setText('请拖入一个本地 MP3、MIDI、WAV 或 JSON 文件。')
            return
        self.source=f
        self.cfg.setValue('last',str(f.parent))
        self.short(self.pick,f.name)
        self.pick.setToolTip(str(f))
        self.name.setText(f.stem)
        self.clear_result()
        self.reset_audio(f)
        self.busy(False)
        self.title.setText('已就绪')
        self.status.setText('已选择音乐，可生成投影或单独导出试听。')
        self.log_btn.hide()

    def clear_result(self):
        self.renderer.stop()
        self.folder=None
        self.data={}
        for b in (self.copy,self.open_btn,self.report,self.viewer,self.supplies):b.setEnabled(False)
        self.title.setText('等待导入音乐' if not self.source else '等待生成')
        self.details.setText('生成后可查看投影尺寸、音符数和验证结果。')
        self.verify.clear()
        self.show_style(self.cfg.value('style','wood'))

    def start(self,audio):
        if not self.source or not self.source.is_file():
            self.status.setText('源文件已移动，请重新选择。')
            return
        if self.job and self.job.isRunning():return
        self.clear_result()
        self.busy(True)
        self.log_btn.hide()
        self.reset_audio(self.source)
        self.title.setText('正在制作…')
        self.status.setText('正在启动本地生成器…')
        self.job=Job([str(self.source),self.name.text().strip(),self.cfg.value('style','wood'),
                      str(int(self.repeat.isChecked())),str(int(audio))])
        self.job.status.connect(self.status.setText)
        self.job.result.connect(self.finished)
        self.job.start()

    def finished(self,folder,error):
        self.busy(False)
        if folder:
            self.cfg.setValue('source/'+Path(folder).name,str(self.source))
            self.cfg.setValue('title/'+Path(folder).name,self.name.text().strip() or self.source.stem)
            self.cfg.sync()
            self.display(Path(folder))
        else:
            self.title.setText('未完成生成')
            self.status.setText(error)
            self.log_btn.show()

    def display(self,folder):
        data=load_result(folder)
        if data is None:
            self.status.setText('作品不完整或已移动，请检查作品目录。')
            return
        self.renderer.stop()
        self.folder=folder
        self.data=data
        self.open_btn.setEnabled(True)
        self.report.setEnabled(bool(data))
        self.copy.setEnabled(bool(data))
        self.show_style(data.get('style',self.cfg.value('style','wood')),False)
        available=bool(data) and self.matches()
        self.viewer.setEnabled(available)
        self.supplies.setEnabled(available)
        if available:
            self.pic.setText('正在渲染实际投影…')
            self.caption.setText('Tuff  ·  CPU')
            self.renderer.request(folder/data['schematic'],'840x520')
        self.short(self.title,Path(data['schematic']).stem if data else self.cfg.value('title/'+folder.name,folder.name))
        if data:
            self.details.setText(' × '.join(map(str,data['size']))+' 格    ·    '+str(data.get('notes','—'))+' 音符    ·    '+clock(data['ticks']*100))
            ok=verified(data,folder)
            self.verify.setText(('✓  两轮验证通过' if ok else '请查看验证报告')+('     ✓  循环通过' if ok and data.get('automatic') is True else ''))
        else:
            self.details.setText('MIDI 与配器试听已就绪，打开作品目录即可取用。')
            self.verify.setText('仅音频作品，未生成投影')
        original=Path(self.cfg.value('source/'+folder.name,''))
        self.reset_audio(original,folder/'preview.mp3')
        self.status.setText('播放与导出对应右侧作品。'+('可在同一时间点切换原曲和试听。' if '原曲' in self.tracks else '原曲仅支持已关联的 MP3 或 WAV。'))
        self.log_btn.hide()

    def history(self):
        dlg=QDialog(self)
        dlg.setWindowTitle('作品历史')
        dlg.resize(610,490)
        box=QVBoxLayout(dlg)
        query=QLineEdit()
        query.setPlaceholderText('搜索作品名称')
        box.addWidget(query)
        listing=QListWidget()
        box.addWidget(listing)
        for folder in sorted(EXPORTS.iterdir(),key=lambda f:f.stat().st_mtime,reverse=True):
            if folder.is_symlink() or not folder.is_dir():continue
            m=load_result(folder)
            if m is None:continue
            title=m.get('schematic',self.cfg.value('title/'+folder.name,folder.name))
            date=datetime.fromtimestamp(folder.stat().st_mtime).strftime('%Y-%m-%d  %H:%M')
            item=QListWidgetItem(title+'\n'+date+'     '+STYLES.get(m.get('style'),'仅音频' if not m else '历史投影'))
            item.setData(Qt.UserRole,str(folder))
            listing.addItem(item)
        def search(text):
            listing.clearSelection()
            for i in range(listing.count()):
                item=listing.item(i)
                item.setHidden(text.casefold() not in item.text().casefold())
        def select():
            item=listing.currentItem()
            if item and not item.isHidden():
                self.display(Path(item.data(Qt.UserRole)))
                dlg.accept()
        query.textChanged.connect(search)
        listing.itemDoubleClicked.connect(lambda *_:select())
        button(box,'载入作品',select,'primary')
        if listing.count():listing.setCurrentRow(0)
        else:label(box,'还没有已生成的作品。')
        dlg.exec()

    def directory(self):
        dest=QFileDialog.getExistingDirectory(self,'选择投影导出目录',self.cfg.value('dest',str(EXPORTS)))
        if dest:
            self.cfg.setValue('dest',dest)
            self.copy.setToolTip(dest)
            self.status.setText('导出目录已设置为 '+dest)
        return dest

    def export(self):
        dest=self.cfg.value('dest','')
        if not dest or not Path(dest).is_dir():dest=self.directory()
        if not dest:return
        try:
            out=export_copy(self.folder/self.data['schematic'],Path(dest),self.data.get('sha256'))
            self.status.setText('已导出到 '+str(out))
        except (OSError,ValueError) as exc:self.status.setText('导出失败  '+str(exc))

    def volume(self,value):
        self.output.setVolume(value/100)
        self.cfg.setValue('volume',value)

    def playing(self):
        return self.player.playbackState()==QMediaPlayer.PlayingState

    def reset_audio(self,source=None,preview=None):
        self.pending=0
        self.player.stop()
        self.player.setSource(QUrl())
        self.tracks={}
        if source and source.suffix.lower() in AUDIO and source.is_file():self.tracks['原曲']=source
        if preview and preview.is_file():self.tracks['试听']=preview
        for key,b in self.trackbuttons.items():
            b.setEnabled(key in self.tracks)
            b.setChecked(False)
        self.play.setEnabled(bool(self.tracks))
        self.seek.setEnabled(bool(self.tracks))
        self.pending=0
        self.position(0)
        if self.tracks:self.switch('试听' if preview else '原曲')

    def switch(self,key):
        target=QUrl.fromLocalFile(str(self.tracks[key]))
        for k,b in self.trackbuttons.items():b.setChecked(k==key)
        if target==self.player.source():return
        resume=self.playing()
        pos=self.player.position()
        self.player.stop()
        self.pending=pos
        self.player.setSource(target)
        if resume:self.player.play()

    def duration(self,duration):
        self.seek.setMaximum(duration)
        self.position(self.player.position())

    def loaded(self,state):
        if state==QMediaPlayer.LoadedMedia and self.pending:
            QTimer.singleShot(0,self.restore_position)

    def restore_position(self):
        if self.pending and self.player.duration():
            pos=self.pending
            self.pending=0
            self.player.setPosition(min(self.player.duration(),pos))
        self.position(self.player.position())

    def position(self,ms):
        if not self.seek.isSliderDown():
            self.seek.blockSignals(True)
            self.seek.setValue(ms)
            self.seek.blockSignals(False)
        self.time.setText(clock(ms)+' / '+clock(self.player.duration()))

    def toggle(self):
        if self.playing():self.player.pause()
        else:self.player.play()

    def closeEvent(self,e):
        if self.job and self.job.isRunning():
            self.status.setText('作品仍在生成，请等待完成后关闭，避免中断音频处理。')
            e.ignore()
            return
        self.renderer.stop()
        self.player.stop()
        self.cfg.sync()
        e.accept()

if __name__=='__main__':
    app=QApplication(sys.argv)
    app.setStyle('Fusion')
    app.setStyleSheet(CSS)
    window=Window()
    window.show()
    sys.exit(app.exec())
