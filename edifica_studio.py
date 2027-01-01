"""EDIFICA Studio desktop visual-only workspace, based on P14 authored wireframes."""
import os, sys, json, math, copy
from pathlib import Path
from PyQt6.QtCore import Qt, QPointF, QRectF, QEvent
from PyQt6.QtGui import QPainter, QPen, QColor, QPolygonF, QIcon, QFont
from PyQt6.QtWidgets import QApplication, QWidget, QFrame, QLabel, QPushButton, QVBoxLayout, QHBoxLayout, QComboBox, QInputDialog, QFileDialog, QMessageBox, QDialog, QFormLayout, QDoubleSpinBox, QDialogButtonBox, QLineEdit
import edifica_core as M
import edifica_bundle as B
BASE=Path(__file__).resolve().parent
BG="#091824"; PANEL="#122b38"; DARK="#101f2c"; LINE="#345566"; ACC="#c7e5ff"; TEXT="#e8f5fa"; MUTED="#a9c4ce"
CSS=f"""QWidget{{font-family:Segoe UI;color:{TEXT};font-size:13px}}
QFrame#shell{{background:{BG};border:1px solid {LINE};border-radius:18px;}}
QFrame#panel{{background:{PANEL};border:1px solid {LINE};border-radius:14px;}}
QFrame#header{{background:{DARK};border-radius:12px;}}
QPushButton{{background:#172f40;border:1px solid {LINE};border-radius:10px;padding:8px 12px;text-align:center;}}
QPushButton:hover{{border-color:{ACC};background:#244254}} QPushButton[active="true"]{{background:{ACC};color:{BG};font-weight:700;}}
QLabel#heading{{font-size:26px;font-weight:700;color:{ACC}}} QLabel#sub{{color:{MUTED};font-size:12px}}
QComboBox,QLineEdit,QDoubleSpinBox{{background:{DARK};border:1px solid {LINE};border-radius:6px;padding:5px;}}
QDialog{{background:{BG};}}"""
TABS=[("Planta 2D",["Parede","Porta","Janela","Cota","Escala"]),("Níveis & mobiliário",["Adicionar nível","Escada","Biblioteca","Materiais","Medidas"]),("Cortes & elevações",["Definir corte","Elevação","Revisar consistência"]),("Visualização 3D & export",["Prévia","Iluminação","Export editável","Verificar unidades"])]
def dlg(parent,title,fields):
    d=QDialog(parent);d.setWindowTitle(title);layout=QFormLayout(d);inputs={}
    for k,default in fields:
        if isinstance(default,list):
            w=QComboBox();w.addItems([str(v) for v in default])
        elif type(default) in (float,int):
            w=QDoubleSpinBox();w.setDecimals(2);w.setRange(-50000,50000);w.setValue(default);w.setSingleStep(100)
        else:w=QLineEdit(str(default))
        inputs[k]=w;layout.addRow(k,w)
    b=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel);b.accepted.connect(d.accept);b.rejected.connect(d.reject);layout.addRow(b)
    if d.exec()!=QDialog.DialogCode.Accepted:return None
    return {k:(w.value() if isinstance(w,QDoubleSpinBox) else w.currentText() if isinstance(w,QComboBox) else w.text()) for k,w in inputs.items()}
class View(QWidget):
    def __init__(self,host):super().__init__();self.host=host;self.setMinimumSize(360,300);self.transform=(1,0,0);self.setMouseTracking(True)
    def paintEvent(self,e):
        qp=QPainter(self);qp.setRenderHint(QPainter.RenderHint.Antialiasing);qp.fillRect(self.rect(),QColor(DARK));pad=34
        host=self.host;p=host.plan;scene=M.build_scene(p);mode=host.tab
        if mode in (0,1):
            rooms=[r for r in p["rooms"] if r["level"]==host.level];walls=[w for w in p["walls"] if w["level"]==host.level];obs=[o for o in p["object_refs"] if o["level"]==host.level]
            pts=[q for w in walls for a in (w["a"],w["b"]) for q in ([a[0]-w["thickness"]/2,a[1]-w["thickness"]/2],[a[0]+w["thickness"]/2,a[1]+w["thickness"]/2])]+[q for r in rooms for q in (r["a"],r["b"])]+[q for o in obs for q in (o["at"],[o["at"][0]+o["w"],o["at"][1]+o["d"]])]
            xs=[x[0] for x in pts]+[0,2000];ys=[x[1] for x in pts]+[0,2000]
            loX,hiX=min(xs)-400,max(xs)+400;loY,hiY=min(ys)-400,max(ys)+400
            scale=min((self.width()-2*pad)/(hiX-loX),(self.height()-2*pad)/(hiY-loY))*host.zoom
            ox=self.width()/2-(loX+hiX)/2*scale;oy=self.height()/2-(loY+hiY)/2*scale;self.transform=(scale,ox,oy)
            xy=lambda a:QPointF(a[0]*scale+ox,a[1]*scale+oy)
            qp.setPen(QPen(QColor(LINE),.65))
            step=500*scale
            if step>7:
                for x in range(math.floor(loX/500)*500,math.ceil(hiX/500)*500,500):qp.drawLine(xy([x,loY]),xy([x,hiY]))
                for y in range(math.floor(loY/500)*500,math.ceil(hiY/500)*500,500):qp.drawLine(xy([loX,y]),xy([hiX,y]))
            for r in rooms:
                rect=QRectF(xy(r["a"]),xy(r["b"]));pen=QPen(QColor("#80cfc7"),1,Qt.PenStyle.DashLine);qp.setPen(pen);qp.setBrush(QColor(40,75,81,80));qp.drawRect(rect);qp.setPen(QColor(TEXT));qp.drawText(rect,Qt.AlignmentFlag.AlignCenter,r["name"]+" (declarado)")
            for w in walls:
                a,b=w["a"],w["b"];pen=QPen(QColor(M.MATERIALS.get(w["material"],"#e3a24a")),max(2,w["thickness"]*scale));pen.setCapStyle(Qt.PenCapStyle.FlatCap);qp.setPen(pen);qp.drawLine(xy(a),xy(b))
                for o in [o for o in p["openings"] if o["wall"]==w["id"]]:
                    d=M.length(w);t0=o["offset"]/d;t1=(o["offset"]+o["width"])/d
                    q0=[a[i]+(b[i]-a[i])*t0 for i in range(2)];q1=[a[i]+(b[i]-a[i])*t1 for i in range(2)]
                    pen=QPen(QColor("#42d8db" if o["kind"]=="janela" else "#ffcb8b"),max(2,w["thickness"]*scale));pen.setCapStyle(Qt.PenCapStyle.FlatCap);qp.setPen(pen);qp.drawLine(xy(q0),xy(q1))
                qp.setPen(QColor(TEXT));qp.drawText(xy([(a[0]+b[0])/2,(a[1]+b[1])/2])+QPointF(4,-9),f'{w["id"]} • {M.length(w)/1000:.2f} m')
            for o in obs:
                a=xy(o["at"]);b=xy([o["at"][0]+o["w"],o["at"][1]+o["d"]]);qp.setPen(QPen(QColor(ACC),1));qp.setBrush(QColor(M.MATERIALS.get(o["material"],"#e3a24a")));qp.drawRect(QRectF(a,b));qp.setPen(QColor(TEXT));qp.drawText(QRectF(a,b),Qt.AlignmentFlag.AlignCenter,o["kind"])
            if host.anchor is not None:
                a=xy(host.anchor);qp.setPen(QPen(QColor("#42d8db"),3));qp.drawEllipse(a,5,5)
            qp.setPen(QColor(MUTED));qp.drawText(15,23,f"Grade 0,50 m • nível {host.level} • {host.zoom:.2f}×")
        else:
            polys=[]
            if mode==2:
                for m in scene["mesh_refs"]:
                    vs=m["vertices"]
                    if host.section is not None:
                        x=host.section;cross=[]
                        edges={(min(f[i],f[(i+1)%4]),max(f[i],f[(i+1)%4])) for f in m["faces"] for i in range(4)}
                        for i,j in edges:
                            a,b=vs[i],vs[j]
                            if abs(a[0]-x)<1e-7:cross.append((a[1],-a[2]))
                            if (a[0]-x)*(b[0]-x)<0:
                                t=(x-a[0])/(b[0]-a[0]);cross.append((a[1]+t*(b[1]-a[1]),-(a[2]+t*(b[2]-a[2]))))
                        if len(cross)>=3:
                            cx=sum(v[0] for v in cross)/len(cross);cy=sum(v[1] for v in cross)/len(cross);cross=sorted(set(cross),key=lambda q:math.atan2(q[1]-cy,q[0]-cx));polys.append((0,cross,m["material"],1))
                    else:
                        for f in m["faces"]:polys.append((sum(vs[i][1] for i in f)/4,[(vs[i][0],-vs[i][2]) for i in f],m["material"],1))
            else:
                for m in scene["mesh_refs"]:
                    vs=m["vertices"]
                    for k,f in enumerate(m["faces"]):
                        coords=[((vs[i][0]-vs[i][1])*.78,(vs[i][0]+vs[i][1])*.38-vs[i][2]) for i in f]
                        depth=sum(vs[i][0]+vs[i][1]+vs[i][2]*.1 for i in f)/4;polys.append((depth,coords,m["material"],[.65,1,.8,.95,.72,.9][k]))
            if polys:
                xs=[q[0] for _,ps,_,_ in polys for q in ps];ys=[q[1] for _,ps,_,_ in polys for q in ps];loX,hiX=min(xs),max(xs);loY,hiY=min(ys),max(ys)
                scale=min((self.width()-2*pad)/max(hiX-loX,500),(self.height()-2*pad)/max(hiY-loY,500))*host.zoom;ox=self.width()/2-(loX+hiX)/2*scale;oy=self.height()/2-(loY+hiY)/2*scale
                for _,ps,mat,light in sorted(polys,key=lambda x:x[0],reverse=(mode==2)):
                    c=QColor(M.MATERIALS.get(mat,"#e3a24a"));c=c.lighter(int(100*light*host.light));qp.setBrush(c);qp.setPen(QPen(QColor(LINE),1));qp.drawPolygon(QPolygonF([QPointF(x*scale+ox,y*scale+oy) for x,y in ps]))
            qp.setPen(QColor(MUTED));qp.drawText(15,23,"Vista isométrica • sem render físico" if mode==3 else f"Corte X = {host.section/1000:.2f} m" if host.section is not None else "Elevação frontal • X/Z")
        qp.end()
    def mousePressEvent(self,e):
        if self.host.tab!=0 or not self.host.drawing:return
        s,ox,oy=self.transform;q=e.position();p=[round((q.x()-ox)/s/100)*100,round((q.y()-oy)/s/100)*100]
        if self.host.anchor is None:self.host.anchor=p;self.host.status.setText("Clique o segundo ponto (snap 100 mm).");self.update()
        else:a=self.host.anchor;self.host.anchor=None;self.host.drawing=False;self.host.add_wall(a,p)
class Studio(QWidget):
    def __init__(self):
        super().__init__();self.setWindowFlags(Qt.WindowType.FramelessWindowHint|Qt.WindowType.Window);self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground);self.setStyleSheet(CSS);self.setWindowTitle("EDIFICA STUDIO");self.setWindowIcon(QIcon(str(BASE/"P14-ICON.png")));self.resize(1240,740);self.setMinimumSize(900,580)
        self.plan=M.sample();self.level="L0";self.tab=0;self.zoom=1.;self.light=1.;self.section=None;self.anchor=None;self.drawing=False;self.history=[];self._drag=None
        outer=QVBoxLayout(self);outer.setContentsMargins(6,6,6,6);shell=QFrame();shell.setObjectName("shell");outer.addWidget(shell);main=QVBoxLayout(shell);main.setContentsMargins(15,13,15,13);main.setSpacing(10)
        header=QFrame();header.setObjectName("header");hh=QHBoxLayout(header);logo=QLabel();logo.setPixmap(QIcon(str(BASE/"P14-ICON.png")).pixmap(38,38));hh.addWidget(logo);heading=QLabel("EDIFICA STUDIO");heading.setObjectName("heading");hh.addWidget(heading);hh.addStretch()
        for label,fn in [("Novo",self.new),("Abrir",self.open),("Salvar",self.save),("Desfazer",self.undo),("–",self.showMinimized),("□",self.toggle_max),("×",self.close)]:
            b=QPushButton(label);b.clicked.connect(fn);hh.addWidget(b)
        header.mousePressEvent=self.drag_start;header.mouseMoveEvent=self.drag_move;main.addWidget(header)
        nav=QHBoxLayout();self.tabs=[]
        for i,(label,_) in enumerate(TABS):
            b=QPushButton(label.replace("&","&&"));b.clicked.connect(lambda _,j=i:self.change_tab(j));self.tabs.append(b);nav.addWidget(b)
        main.addLayout(nav);body=QHBoxLayout();main.addLayout(body,1)
        self.controls=QFrame();self.controls.setObjectName("panel");self.controls.setFixedWidth(218);self.tools=QVBoxLayout(self.controls);body.addWidget(self.controls)
        center=QFrame();center.setObjectName("panel");cl=QVBoxLayout(center);self.title=QLabel();self.title.setObjectName("heading");cl.addWidget(self.title);self.canvas=View(self);cl.addWidget(self.canvas,1);body.addWidget(center,1)
        side=QFrame();side.setObjectName("panel");side.setFixedWidth(224);ss=QVBoxLayout(side);ss.addWidget(QLabel("ESTADO / PROVA"));self.levels=QComboBox();self.levels.currentTextChanged.connect(self.level_changed);ss.addWidget(self.levels);self.proof=QLabel();self.proof.setWordWrap(True);self.proof.setAlignment(Qt.AlignmentFlag.AlignTop);ss.addWidget(self.proof,1);b=QPushButton("Ver evidência");b.clicked.connect(self.review);ss.addWidget(b);body.addWidget(side)
        self.status=QLabel("Estudo visual • não é projeto executivo ou estrutural");self.status.setObjectName("sub");main.addWidget(self.status)
        self.change_tab(0)
    def drag_start(self,e):
        if e.button()==Qt.MouseButton.LeftButton:self._drag=e.globalPosition().toPoint()-self.frameGeometry().topLeft()
    def drag_move(self,e):
        if self._drag is not None and e.buttons()&Qt.MouseButton.LeftButton:self.move(e.globalPosition().toPoint()-self._drag)
    def toggle_max(self):self.showNormal() if self.isMaximized() else self.showMaximized()
    def change_tab(self,i):
        self.tab=i;self.anchor=None;self.drawing=False;self.title.setText(TABS[i][0])
        for k,b in enumerate(self.tabs):b.setProperty("active",k==i);b.style().unpolish(b);b.style().polish(b)
        while self.tools.count():
            it=self.tools.takeAt(0);w=it.widget()
            if w:w.hide();w.deleteLater()
        self.tools.addWidget(QLabel("CONTROLES"))
        actions={"Comodo declarado":self.add_room,"Pacote com recibo":self.export_bundle,"Parede":self.wall_mode,"Porta":lambda:self.opening("porta"),"Janela":lambda:self.opening("janela"),"Cota":self.dimension,"Escala":self.scale_dialog,"Adicionar nível":self.add_level,"Escada":lambda:self.add_object("escada esquemática"),"Biblioteca":self.add_object,"Materiais":self.material,"Medidas":self.review,"Definir corte":self.cut,"Elevação":self.elevation,"Revisar consistência":self.review,"Prévia":lambda:self.canvas.update(),"Iluminação":self.lighting,"Export editável":self.export,"Verificar unidades":self.units}
        for label in TABS[i][1]+(["Comodo declarado"] if i==0 else ["Pacote com recibo"] if i==3 else [])+(["Editar elemento","Excluir elemento"] if i in (0,1) else []):
            b=QPushButton(label);b.clicked.connect(self.edit_element if label=="Editar elemento" else self.delete_element if label=="Excluir elemento" else actions[label]);self.tools.addWidget(b)
        self.tools.addStretch();self.refresh()
    def mutate(self,fn):
        try:
            p=copy.deepcopy(self.plan);fn(p);p["revision"]+=1;p=M.validate(p);self.history.append(self.plan);self.plan=p;self.refresh()
        except Exception as e:QMessageBox.warning(self,"Geometria incompatível",str(e))
    def refresh(self):
        self.levels.blockSignals(True);self.levels.clear();self.levels.addItems([l["id"] for l in self.plan["levels"]]);self.levels.setCurrentText(self.level if self.level in [l["id"] for l in self.plan["levels"]] else self.plan["levels"][0]["id"]);self.level=self.levels.currentText();self.levels.blockSignals(False)
        sc=M.build_scene(self.plan);q=M.quantities(self.plan);self.proof.setText(f"{self.plan['title']}\nRevisão {self.plan['revision']}\n\nUnidade: mm\nParedes: {len(self.plan['walls'])}\nAberturas: {q['openings']}\nNíveis: {len(self.plan['levels'])}\nComodos: {len(self.plan['rooms'])} (declarados)\nÁrea declarada, união por níveis: {q['declared_room_area']['sum_level_union_m2']:.2f} m²\nSobrecontagem: {q['declared_room_area']['duplicate_counted_m2']:.2f} m²\nObjetos: {q['objects']}\nAlertas: {len(sc['unresolved'])}\nRoundtrip: {'OK' if M.roundtrip(self.plan)['identical'] else 'falhou'}\n\nSEM CERTIFICAÇÃO\nEscala gráfica; exportação geométrica visual.");self.canvas.update()
    def level_changed(self,l):
        if l:self.level=l;self.refresh()
    def uid(self,prefix):
        used={x["id"] for k in ["levels","walls","openings","object_refs","constraints","rooms"] for x in self.plan[k]};i=0
        while prefix+str(i) in used:i+=1
        return prefix+str(i)
    def wall_mode(self):
        self.drawing=True;self.anchor=None;self.status.setText("Clique dois pontos na planta ou use botão Editar elemento para cotas precisas.")
        if QMessageBox.question(self,"Parede","Inserir coordenadas numéricas em vez de desenhar?")==QMessageBox.StandardButton.Yes:self.drawing=False;self.add_wall([0,0],[2500,0])
    def add_wall(self,a,b):
        height=next(l["height"] for l in self.plan["levels"] if l["id"]==self.level)
        v=dlg(self,"Parede visual (mm)",[("X1",a[0]),("Y1",a[1]),("X2",b[0]),("Y2",b[1]),("Espessura",150),("Altura",height),("Material",list(M.MATERIALS))])
        if v:self.mutate(lambda p:p["walls"].append({"id":self.uid("W"),"level":self.level,"a":[v["X1"],v["Y1"]],"b":[v["X2"],v["Y2"]],"thickness":v["Espessura"],"height":v["Altura"],"material":v["Material"]}))
    def opening(self,kind):
        ws=[w["id"] for w in self.plan["walls"] if w["level"]==self.level]
        if not ws:return self.status.setText("Crie uma parede primeiro.")
        v=dlg(self,kind.title()+" (mm)",[("Parede",ws),("Distância inicial",300),("Largura",900),("Peitoril",0 if kind=="porta" else 900),("Altura",2100 if kind=="porta" else 1000)])
        if v:self.mutate(lambda p:p["openings"].append({"id":self.uid("A"),"wall":v["Parede"],"kind":kind,"offset":v["Distância inicial"],"width":v["Largura"],"sill":v["Peitoril"],"height":v["Altura"]}))
    def dimension(self):
        ws=[w["id"] for w in self.plan["walls"]]
        if not ws:return
        v=dlg(self,"Cota / restrição visual",[("Parede",ws),("Restrição",["length","horizontal","vertical"]),("Medida (mm)",2500),("Tolerância (mm)",1)])
        if not v:return
        c={"id":self.uid("C"),"kind":v["Restrição"],"targets":[v["Parede"]],"value":v["Medida (mm)"],"tolerance":v["Tolerância (mm)"]};self.mutate(lambda p:p["constraints"].append(c))
        if QMessageBox.question(self,"Alinhamento","Aplicar proposta explícita de ajuste geométrico?")==QMessageBox.StandardButton.Yes:
            try:nextp=M.propose_alignment(self.plan,c["id"]);self.history.append(self.plan);self.plan=nextp;self.refresh()
            except Exception as e:QMessageBox.warning(self,"Ajuste recusado",str(e))
    def scale_dialog(self):
        x,ok=QInputDialog.getDouble(self,"Escala gráfica","Zoom",self.zoom,.3,3,2)
        if ok:self.zoom=x;self.canvas.update()
    def add_room(self):
        v=dlg(self,"Comodo retangular declarado (mm)",[("Nome","Comodo"),("X1",100),("Y1",100),("X2",2400),("Y2",2000)])
        if v:self.mutate(lambda p:p["rooms"].append({"id":self.uid("R"),"level":self.level,"name":v["Nome"],"a":[v["X1"],v["Y1"]],"b":[v["X2"],v["Y2"]],"provenance":"user_declared_visual"}))
    def export_bundle(self):
        path,_=QFileDialog.getSaveFileName(self,"Salvar pacote visual com recibo","edifica.zip","ZIP (*.zip)")
        if path:
            try:
                data=B.dump_bundle(self.plan,self.level)
                with Path(path).open("xb") as f:f.write(data)
                self.status.setText("Pacote visual salvo; JSON editavel, SVG, OBJ e recibo verificado.")
            except Exception as e:QMessageBox.warning(self,"Exportacao recusada",str(e))
    def add_level(self):
        v=dlg(self,"Novo nível (mm)",[("Nome","Piso superior"),("Elevação",3000),("Altura visual",2800)])
        if v:self.mutate(lambda p:p["levels"].append({"id":self.uid("L"),"name":v["Nome"],"z":v["Elevação"],"height":v["Altura visual"]}))
    def add_object(self,kind=None):
        if not kind:
            kind,ok=QInputDialog.getItem(self,"Biblioteca visual","Objeto",list(M.CATALOG),0,False)
            if not ok:return
        w,d,h=M.CATALOG[kind];v=dlg(self,"Inserir "+kind+" (mm)",[("X",500),("Y",500),("Largura",w),("Profundidade",d),("Altura",h),("Material",list(M.MATERIALS))])
        if v:self.mutate(lambda p:p["object_refs"].append({"id":self.uid("O"),"level":self.level,"kind":kind,"at":[v["X"],v["Y"]],"w":v["Largura"],"d":v["Profundidade"],"h":v["Altura"],"material":v["Material"]}))
    def material(self):
        ids=[w["id"] for k in ("walls","object_refs") for w in self.plan[k]]
        if not ids:return
        v=dlg(self,"Material visual",[("Elemento",ids),("Material",list(M.MATERIALS))])
        if v:self.mutate(lambda p:[x.update(material=v["Material"]) for k in ("walls","object_refs") for x in p[k] if x["id"]==v["Elemento"]])
    def edit_element(self):
        ids=[x["id"] for k in ("walls","openings","object_refs","rooms") for x in self.plan[k]]
        if not ids:return
        i,ok=QInputDialog.getItem(self,"Editar elemento","ID",ids,0,False)
        if not ok:return
        k,x=next((k,x) for k in ("walls","openings","object_refs","rooms") for x in self.plan[k] if x["id"]==i)
        if k=="walls":fields=[("X1",x["a"][0]),("Y1",x["a"][1]),("X2",x["b"][0]),("Y2",x["b"][1]),("thickness",x["thickness"]),("height",x["height"])]
        elif k=="rooms":fields=[("name",x["name"]),("X1",x["a"][0]),("Y1",x["a"][1]),("X2",x["b"][0]),("Y2",x["b"][1])]
        elif k=="openings":fields=[(f,x[f]) for f in ("offset","width","sill","height")]
        else:fields=[("X",x["at"][0]),("Y",x["at"][1])]+[(f,x[f]) for f in ("w","d","h")]
        v=dlg(self,"Editar "+i+" (mm)",fields)
        if not v:return
        def op(p):
            t=next(x for x in p[k] if x["id"]==i)
            if k in ("walls","rooms"):t["a"]=[v.pop("X1"),v.pop("Y1")];t["b"]=[v.pop("X2"),v.pop("Y2")]
            if k=="object_refs":t["at"]=[v.pop("X"),v.pop("Y")]
            t.update(v)
        self.mutate(op)
    def delete_element(self):
        ids=[x["id"] for k in ("walls","openings","object_refs","rooms") for x in self.plan[k]]
        if not ids:return
        i,ok=QInputDialog.getItem(self,"Excluir elemento","ID",ids,0,False)
        if ok and QMessageBox.question(self,"Confirmar","Remover elemento e seus vínculos dependentes da planta visual?")==QMessageBox.StandardButton.Yes:
            def op(p):
                p["walls"]=[x for x in p["walls"] if x["id"]!=i];p["openings"]=[x for x in p["openings"] if x["id"]!=i and x["wall"]!=i];p["object_refs"]=[x for x in p["object_refs"] if x["id"]!=i];p["rooms"]=[x for x in p["rooms"] if x["id"]!=i];p["constraints"]=[x for x in p["constraints"] if i not in x["targets"]]
            self.mutate(op)
    def cut(self):
        x,ok=QInputDialog.getDouble(self,"Corte visual","Plano X (mm)",2000,-50000,50000,1)
        if ok:self.section=x;self.canvas.update()
    def elevation(self):self.section=None;self.canvas.update()
    def lighting(self):
        x,ok=QInputDialog.getDouble(self,"Iluminação esquemática","Fator de luz visual",self.light,.5,1.8,2)
        if ok:self.light=x;self.canvas.update()
    def review(self):
        s=M.build_scene(self.plan);q=M.quantities(self.plan);msg="\n".join([f'{v["ref"]}: {v["reason"]}' for v in s["unresolved"]]) or "Nenhuma incompatibilidade no subconjunto geométrico testado."
        QMessageBox.information(self,"Relatório visual",msg+"\n\n"+json.dumps(q,ensure_ascii=False,indent=2)+"\n\nNão valida estrutura, carga, fundação ou segurança.")
    def units(self):QMessageBox.information(self,"Unidades","Modelo e export OBJ: milímetros; OBJ Y-up. Mesa3D gira Y-up para Z-up. Não encaminhar impressão automaticamente. SVG gráfico, JSON paramétrico editável.")
    def export(self):
        kind,ok=QInputDialog.getItem(self,"Exportar","Formato",["JSON editável","SVG planta","OBJ visual Mesa3D"],0,False)
        if not ok:return
        ext={"JSON editável":"json","SVG planta":"svg","OBJ visual Mesa3D":"obj"}[kind]
        path,_=QFileDialog.getSaveFileName(self,"Exportar estudo","edifica."+ext,"*."+ext)
        if path:Path(path).write_text(M.dumps(self.plan) if ext=="json" else M.svg_text(self.plan,self.level) if ext=="svg" else M.obj_text(self.plan),encoding="utf8");self.status.setText("Exportação visual salva: "+ext)
    def new(self):
        if QMessageBox.question(self,"Nova planta","Iniciar planta vazia? Salve antes se desejar preservar a revisão.")==QMessageBox.StandardButton.Yes:self.history.append(self.plan);self.plan=M.new_plan();self.refresh()
    def save(self):
        f,_=QFileDialog.getSaveFileName(self,"Salvar planta","planta.json","JSON (*.json)")
        if f:Path(f).write_text(M.dumps(self.plan),encoding="utf8");self.status.setText("Planta editável salva.")
    def open(self):
        f,_=QFileDialog.getOpenFileName(self,"Abrir planta","","Planta EDIFICA (*.json *.zip)")
        if f:
            try:
                p,receipt=B.load_path(f);M.build_scene(p);self.history.append(self.plan);self.plan=p;self.refresh();self.status.setText("Planta importada; "+receipt["schema"]+" (visual, sem certificacao).")
            except Exception as e:QMessageBox.warning(self,"Importação recusada",str(e))
    def undo(self):
        if self.history:self.plan=self.history.pop();self.refresh()
def main():
    app=QApplication(sys.argv);w=Studio();w.show();sys.exit(app.exec())
if __name__=="__main__":main()
