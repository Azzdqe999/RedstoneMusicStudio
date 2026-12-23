"""Read-only workbench for studio exports. No generator imports."""
import csv
import json
from collections import Counter
from functools import lru_cache
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, Signal, QPoint
from PySide6.QtGui import QPixmap, QPainter, QColor
from PySide6.QtWidgets import (QDialog, QHBoxLayout, QVBoxLayout, QPushButton, QLabel,
    QSlider, QFileDialog, QWidget, QLineEdit, QTableWidget, QTableWidgetItem,
    QHeaderView, QAbstractItemView, QTabWidget, QMessageBox, QComboBox, QApplication)

ROOT=Path(__file__).resolve().parents[1]
import os
JAR=Path(os.environ['MC_JAR'])
INSTANCE=JAR.parents[2]
@lru_cache(maxsize=1)
def translations():
    assets=INSTANCE/'assets'
    try:
        h=json.loads((assets/'indexes/30.json').read_text('utf8'))['objects']['minecraft/lang/zh_cn.json']['hash']
        return json.loads((assets/'objects'/h[:2]/h).read_text('utf8'))
    except (KeyError,OSError,ValueError):
        return {}

def localized(key):
    lang=translations()
    return lang.get('item.minecraft.'+key,lang.get('block.minecraft.'+key,key))

def read_grid(path,size,positions=False):
    """Decode the single-region palette and packed longs written by the studio."""
    import gzip
    import io
    import struct
    import math
    with gzip.open(path,'rb') as src:
        data=src.read(16*1024*1024)
    buf=io.BytesIO(data)
    def take(n):
        if n<0 or n>len(data)-buf.tell():raise ValueError('投影数据不完整')
        return buf.read(n)
    def integer(n):
        return int.from_bytes(take(n),'big',signed=n==4)
    def string():
        return take(integer(2)).decode('utf8','replace')
    def value(kind,depth=0):
        if depth>48:raise ValueError('投影层级异常')
        if 1<=kind<=6:return take((1,2,4,8,4,8)[kind-1])
        if kind in (7,11,12):return take(integer(4)*{7:1,11:4,12:8}[kind])
        if kind==8:return string()
        if kind==9:
            t,n=integer(1),integer(4)
            if not 0<=n<=250000:raise ValueError('投影列表长度异常')
            return [value(t,depth+1) for _ in range(n)]
        if kind==10:
            group={}
            while (t:=integer(1)):
                key=string()
                group[key]=value(t,depth+1)
            return group
        raise ValueError('不支持的 NBT 类型')
    if integer(1)!=10:raise ValueError('无效的投影文件')
    string()
    regions=value(10)['Regions']
    if len(regions)!=1:raise ValueError('仅支持本软件的单区域投影')
    region=next(iter(regions.values()))
    dims=[abs(int.from_bytes(region['Size'][axis],'big',signed=True)) for axis in 'xyz']
    if (size is not None and dims!=size) or math.prod(dims)>1000000:raise ValueError('尺寸与报告不符')
    pal=region['BlockStatePalette']
    bits=max(2,(len(pal)-1).bit_length())
    words=[x[0] for x in struct.iter_unpack('>Q',region['BlockStates'])]
    if len(words)*64<math.prod(dims)*bits:raise ValueError('方块数据缺失')
    words.append(0)
    mask=(1<<bits)-1
    counts=Counter()
    cells=[]
    names=[entry['Name'].removeprefix('minecraft:') for entry in pal]
    w,h,d=dims
    for offset in range(0,math.prod(dims)*bits,bits):
        i,j=divmod(offset,64)
        index=((words[i]>>j)|(words[i+1]<<(64-j)))&mask
        if positions:
            if names[index] not in ('air','cave_air','void_air'):
                row,x=divmod(offset//bits,w)
                y,z=divmod(row,d)
                cells.append((x,y,z,names[index]))
        else:counts[index]+=1
    if positions:return cells
    return pal,counts

def materials(folder,report):
    pal,counts=read_grid(folder/report['schematic'],report['size'])
    blocks=Counter()
    items=Counter()
    for index,n in counts.items():
        entry=pal[index]
        k=entry['Name'].removeprefix('minecraft:')
        if k in ('air','cave_air','void_air'):continue
        blocks[k]+=n
        key='redstone' if k=='redstone_wire' else k.replace('_wall_sign','_sign').replace('_wall_torch','_torch')
        double=k.endswith('_slab') and entry.get('Properties',{}).get('type')=='double'
        items[key]+=n*(2 if double else 1)
    if dict(blocks)!=report['materials']:raise ValueError('材料数量与生成报告不一致')
    return items

def capacity(k):
    return 16 if k.endswith('_sign') else 64

def stacks(k,n):
    a,b=divmod(n,capacity(k))
    return (f'{a} 组' if a else '')+(' + ' if a and b else '')+(f'{b} 个' if b else '')

def slots(k,n):
    return (n+capacity(k)-1)//capacity(k)

def summary(items):
    count=sum(slots(k,n) for k,n in items.items())
    return f'{len(items)} 种    /    {sum(items.values()):,} 件    /    {count:,} 格    /    混装需 {(count+26)//27} 个潜影盒'

def export_csv(path,items,done):
    with Path(path).open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(['材料','物品 ID','数量','每组','组数与余量','占用格数','已备齐'])
        for k,n in items.most_common():
            writer.writerow([localized(k),'minecraft:'+k,n,capacity(k),stacks(k,n),slots(k,n),'是' if k in done else '否'])

def btn(layout,text,fn):
    b=QPushButton(text)
    b.clicked.connect(lambda checked=False:fn())
    b.setCursor(Qt.PointingHandCursor)
    layout.addWidget(b)
    return b

class Render(QWidget):
    """Orthographic block diagram using only Qt and the exported palette."""
    ready=Signal(QPixmap)
    failed=Signal(str)

    def __init__(self,parent):
        super().__init__(parent)
        self.hide()
        self.timer=QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.draw)
        self.key=None

    def request(self,source,size,yaw=45,pitch=-27,cut=None):
        self.args=source,size,yaw,pitch,cut
        self.timer.start(0)

    def stop(self):
        self.timer.stop()

    def draw(self):
        source,size,yaw,pitch,cut=self.args
        try:
            key=source,source.stat().st_mtime_ns
            if key!=self.key:
                self.cells=read_grid(source,None,positions=True)
                self.key=key
            image=self.project(*map(int,size.split('x')),yaw,pitch,cut)
        except (OSError,ValueError,IndexError,TypeError,KeyError) as exc:
            self.failed.emit('无法读取投影：'+str(exc))
            return
        self.ready.emit(image)

    @staticmethod
    def material(name):
        colors={'note_block':'#bc663c','redstone_wire':'#f03f39','repeater':'#dbd1bd',
                'comparator':'#f5ad66','glowstone':'#ffd46d','lantern':'#ffad36',
                'gold_block':'#efb932','stone':'#909aa7','clay':'#9baace',
                'dirt':'#77513e','honey_block':'#ec9925','packed_ice':'#739ad9',
                'lever':'#f64c3b','stone_button':'#a73231','composter':'#865a3c'}
        if name in colors:return colors[name]
        for word,color in [('glass','#6aa8c5'),('quartz','#f5efdc'),('deepslate','#545366'),
                           ('wool','#e7e6dc'),('bone','#dcd1b3'),('oak','#98663d'),
                           ('spruce','#654a34'),('birch','#d0b679'),('copper','#cc7052')]:
            if word in name:return color
        return '#a09a94'

    def project(self,width,height,yaw,pitch,cut):
        import math
        from PySide6.QtCore import QPointF
        from PySide6.QtGui import QPolygonF,QPen
        a,b=math.radians(yaw),math.radians(-pitch)
        c,s=math.cos(a),math.sin(a)
        cb,sb=math.cos(b),math.sin(b)
        limits=[int(x) for x in cut.split(':')] if cut else [0,1000000]
        points=[]
        for x,y,z,k in self.cells:
            if limits[0]<=y<=limits[-1]:
                t=x*s+z*c
                points.append((t*cb+y*sb,x*c-z*s,t*sb-y*cb,k))
        image=QPixmap(width,height)
        image.fill(QColor('#121720'))
        if not points:return image
        points.sort()
        low=min(p[1] for p in points)
        high=max(p[1] for p in points)
        top=min(p[2] for p in points)
        bottom=max(p[2] for p in points)
        scale=min(width/(high-low+2.6),height/(bottom-top+2.6))
        cx=(width-scale*(low+high))/2
        cy=(height-scale*(top+bottom))/2
        radius=math.ceil(scale)+3
        cache={}
        def sprite(k):
            base=QColor(self.material(k))
            size=2*radius
            tile=QPixmap(size,size)
            tile.fill(Qt.transparent)
            pen=QPainter(tile)
            pen.setRenderHint(QPainter.Antialiasing)
            pen.setPen(QPen(base.darker(175),0.65))
            def at(x,y,z):
                return QPointF(radius+(x*c-z*s)*scale,radius+((x*s+z*c)*sb-y*cb)*scale)
            def face(corners,color):
                pen.setBrush(color)
                pen.drawPolygon(QPolygonF([at(*xyz) for xyz in corners]))
            h=-.42 if k=='redstone_wire' else -.26 if k in ('repeater','comparator') else 0 if k.endswith('_slab') else .5
            dx=.5 if s>=0 else -.5
            dz=.5 if c>=0 else -.5
            face([(dx,-.5,-.5),(dx,-.5,.5),(dx,h,.5),(dx,h,-.5)],base.darker(145))
            face([(-.5,-.5,dz),(.5,-.5,dz),(.5,h,dz),(-.5,h,dz)],base.darker(117))
            roof=h if sb>=0 else -.5
            face([(-.5,roof,-.5),(.5,roof,-.5),(.5,roof,.5),(-.5,roof,.5)],base.lighter(116))
            if k in ('repeater','comparator','note_block'):
                pen.setPen(Qt.NoPen)
                color=QColor('#7f331d' if k=='note_block' else '#cf3027')
                face([(-.26,roof,-.2),(.26,roof,-.2),(.26,roof,.2),(-.26,roof,.2)],color)
            pen.end()
            return tile
        painter=QPainter(image)
        for _,u,v,k in points:
            if k not in cache:cache[k]=sprite(k)
            painter.drawPixmap(round(cx+scale*u)-radius,round(cy+scale*v)-radius,cache[k])
        painter.end()
        return image

class Canvas(QWidget):
    rotate=Signal(int,int)
    def __init__(self):
        super().__init__()
        self.setMinimumSize(420,280)
        self.pic=QPixmap()
        self.reset()
        self.setCursor(Qt.OpenHandCursor)

    def reset(self):
        self.zoom=1.
        self.pan=QPoint()
        self.update()

    def frame(self):
        size=self.pic.size().scaled(self.size(),Qt.KeepAspectRatio)*self.zoom
        return self.rect().center()-QPoint(size.width()//2,size.height()//2)+self.pan,size

    def paintEvent(self,e):
        painter=QPainter(self)
        painter.fillRect(self.rect(),QColor('#101216'))
        if not self.pic.isNull():
            pos,size=self.frame()
            painter.setRenderHint(QPainter.SmoothPixmapTransform)
            painter.drawPixmap(pos.x(),pos.y(),size.width(),size.height(),self.pic)
        painter.end()

    def mousePressEvent(self,e):
        self.at=e.position().toPoint()
        self.setCursor(Qt.ClosedHandCursor)

    def mouseMoveEvent(self,e):
        if not e.buttons() or not hasattr(self,'at'):return
        delta=e.position().toPoint()-self.at
        self.at=e.position().toPoint()
        if e.buttons() & Qt.RightButton:
            self.pan+=delta
            self.update()
        else:self.rotate.emit(delta.x(),delta.y())

    def mouseReleaseEvent(self,e):
        self.setCursor(Qt.OpenHandCursor)

    def wheelEvent(self,e):
        z=max(1,min(7,self.zoom*1.18**(e.angleDelta().y()/120)))
        point=e.position().toPoint()-self.rect().center()
        self.pan=point-(point-self.pan)*(z/self.zoom) if z>1 else QPoint()
        self.zoom=z
        self.update()

    def mouseDoubleClickEvent(self,e):
        self.reset()

class Inspector(QDialog):
    def __init__(self,parent,folder,report,cfg,tab=0):
        super().__init__(parent)
        self.cfg=cfg
        self.report=report
        self.source=folder/report['schematic']
        self.key='supplies/'+report['sha256']
        self.setWindowTitle(self.source.stem+'   /   红石乐匣')
        screen=self.screen().availableGeometry()
        self.resize(min(990,screen.width()-32),min(690,screen.height()-65))
        self.setStyleSheet("""
        QTabWidget::pane {border:1px solid #343945;}
        QTabBar::tab {padding:12px 26px;background:#191c22;color:#b4bdcd}
        QTabBar::tab:selected {color:#ff8877;border-bottom:2px solid #ff735d}
        QTableWidget {background:#15181e;alternate-background-color:#1b1f26;gridline-color:#30353e;border:0}
        QHeaderView::section {background:#292e37;color:#bec6d4;padding:9px;border:0}
        QTableWidget::indicator {background:#272e39;border:1px solid #718196;width:16px;height:16px;border-radius:4px}
        QTableWidget::indicator:checked {background:#70d3ad;border:3px solid #315646}
        QComboBox {background:#262c36;padding:8px;border:1px solid #393e48;border-radius:6px}
        """)
        outer=QVBoxLayout(self)
        self.tabs=QTabWidget()
        outer.addWidget(self.tabs)
        page=QWidget()
        self.tabs.addTab(page,'三维预览')
        layout=QVBoxLayout(page)
        tools=QHBoxLayout()
        layout.addLayout(tools)
        self.mode=QComboBox()
        self.mode.addItems(['整机','逐层剖切','仅看单层','控制室所在层'])
        tools.addWidget(self.mode)
        self.layer=QSlider(Qt.Horizontal)
        self.layer.setRange(0,report['size'][1]-1)
        self.layer.setValue(self.center())
        self.y=QLabel()
        tools.addWidget(self.layer,1)
        tools.addWidget(self.y)
        btn(tools,'俯视',lambda:self.set_view(0,-85))
        btn(tools,'复位',self.reset)
        self.save=btn(tools,'导出 PNG',self.png)
        self.canvas=Canvas()
        layout.addWidget(self.canvas,1)
        self.note=QLabel()
        self.note.setWordWrap(True)
        self.note.setObjectName('dim')
        layout.addWidget(self.note)
        self.render=Render(self)
        self.render.ready.connect(self.show_image)
        self.render.failed.connect(self.note.setText)
        self.delay=QTimer(self)
        self.delay.setSingleShot(True)
        self.delay.timeout.connect(self.refresh)
        self.canvas.rotate.connect(self.turn)
        self.yaw,self.pitch=45,-27
        self.mode.currentIndexChanged.connect(self.changed)
        self.layer.valueChanged.connect(self.changed)
        self.resources(folder)
        self.tabs.setCurrentIndex(tab)
        self.tabs.currentChanged.connect(self.changed)
        self.changed()

    def center(self):
        seat=self.report.get('seat')
        return seat[1]+1 if seat else self.report['size'][1]//2

    def set_view(self,yaw,pitch):
        self.yaw,self.pitch=yaw,pitch
        self.canvas.reset()
        self.changed()

    def turn(self,x,y):
        self.yaw=(self.yaw+x)%360
        self.pitch=min(85,max(-85,self.pitch+y))
        self.changed()

    def reset(self):
        self.mode.setCurrentIndex(0)
        self.set_view(45,-27)

    def changed(self,*args):
        if self.tabs.currentIndex()!=0:
            self.delay.stop()
            return
        m=self.mode.currentIndex()
        self.layer.setEnabled(m in (1,2))
        level=self.layer.value()
        c=self.center()
        self.cut=[None,f'0:{level}',str(level),f'{max(0,c-2)}:{min(self.layer.maximum(),c+2)}'][m]
        self.y.setText('Y  '+(self.cut or '全部'))
        self.note.setText('正在渲染…')
        self.save.setEnabled(False)
        if not self.delay.isActive():self.delay.start(85)

    def refresh(self):
        self.render.request(self.source,'1440x900',self.yaw,self.pitch,self.cut)

    def show_image(self,pic):
        if self.delay.isActive():
            self.canvas.pic=pic
            self.canvas.update()
            return
        self.canvas.pic=pic
        self.canvas.update()
        self.save.setEnabled(True)
        self.note.setText(f'方位 {self.yaw}°    俯仰 {self.pitch}°     ·     左键旋转     滚轮缩放     右键平移     双击恢复缩放     ·     内置方块视图')

    def png(self):
        path,_=QFileDialog.getSaveFileName(self,'保存当前角度与切片',str(self.source.with_suffix('.png')),'PNG (*.png)')
        if path and not self.canvas.pic.save(path,'PNG'):
            QMessageBox.warning(self,'导出失败','无法写入图片。')

    def resources(self,folder):
        page=QWidget()
        self.tabs.addTab(page,'生存材料')
        layout=QVBoxLayout(page)
        try:self.items=materials(folder,self.report)
        except (KeyError,TypeError,AttributeError,IndexError,OSError,ValueError) as e:
            layout.addWidget(QLabel('无法核对材料，未显示估算值。  '+str(e)))
            return
        self.checked=set(self.cfg.value(self.key,'').split(',')) & self.items.keys()
        label=QLabel(summary(self.items))
        label.setObjectName('sub')
        layout.addWidget(label)
        line=QHBoxLayout()
        layout.addLayout(line)
        self.search=QLineEdit()
        self.search.setPlaceholderText('搜索中文名称或物品 ID')
        line.addWidget(self.search,1)
        self.hide_done=btn(line,'仅看未备齐',self.filter)
        self.hide_done.setCheckable(True)
        btn(line,'复制未备齐',self.copy_list)
        btn(line,'导出 CSV',self.csv)
        self.table=QTableWidget(len(self.items),6)
        t=self.table
        t.setHorizontalHeaderLabels(['备齐','材料','物品 ID','数量','组数与余量','占用格数'])
        t.verticalHeader().hide()
        t.verticalHeader().setDefaultSectionSize(36)
        t.setEditTriggers(QAbstractItemView.NoEditTriggers)
        t.setAlternatingRowColors(True)
        t.setSelectionBehavior(QAbstractItemView.SelectRows)
        t.setShowGrid(False)
        t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        t.horizontalHeader().setSectionResizeMode(2,QHeaderView.Stretch)
        for i,(k,n) in enumerate(self.items.most_common()):
            check=QTableWidgetItem()
            check.setFlags(Qt.ItemIsEnabled|Qt.ItemIsUserCheckable)
            check.setCheckState(Qt.Checked if k in self.checked else Qt.Unchecked)
            t.setItem(i,0,check)
            for col,val in enumerate([localized(k),k,str(n),stacks(k,n),str(slots(k,n))],1):
                t.setItem(i,col,QTableWidgetItem(val))
        layout.addWidget(t)
        self.progress=QLabel()
        layout.addWidget(self.progress)
        layout.addWidget(QLabel('按整份投影的放置物品统计，不拆合成原料。告示牌每组 16 个。发光文字另需荧光墨囊和染料。' if any(k.endswith('_sign') for k in self.items) else '按整份投影的放置物品统计，不拆合成原料。'))
        t.itemChanged.connect(self.tick)
        self.search.textChanged.connect(self.filter)
        self.filter()

    def tick(self,item):
        if item.column()!=0:return
        k=self.table.item(item.row(),2).text()
        if item.checkState()==Qt.Checked:self.checked.add(k)
        else:self.checked.discard(k)
        self.cfg.setValue(self.key,','.join(sorted(self.checked)))
        self.filter()

    def filter(self,*args):
        query=self.search.text().strip().casefold().removeprefix('minecraft:')
        for i,k in enumerate(self.items_sorted()):
            self.table.setRowHidden(i,(self.hide_done.isChecked() and k in self.checked) or query not in (k+localized(k)).casefold())
        self.progress.setText(f'已备齐 {len(self.checked)} / {len(self.items)} 种    ·    剩余 {sum(n for k,n in self.items.items() if k not in self.checked):,} 件')

    def items_sorted(self):
        return [k for k,n in self.items.most_common()]

    def copy_list(self):
        QApplication.clipboard().setText('\n'.join(f'{localized(k)} × {self.items[k]}    {stacks(k,self.items[k])}' for k in self.items_sorted() if k not in self.checked))

    def csv(self):
        path,_=QFileDialog.getSaveFileName(self,'导出完整材料清单',str(self.source.with_suffix(''))+' 材料.csv','CSV (*.csv)')
        if path:
            try:export_csv(path,self.items,self.checked)
            except OSError as e:QMessageBox.warning(self,'导出失败',str(e))

    def done_dialog(self):
        self.delay.stop()
        self.render.stop()

    def done(self,result):
        self.done_dialog()
        super().done(result)
