import os,json,tempfile
os.environ['QT_QPA_PLATFORM']='offscreen'
from pathlib import Path
from unittest.mock import patch
from PyQt6.QtWidgets import QApplication,QPushButton
from PyQt6.QtGui import QFontDatabase,QFont
from PyQt6.QtTest import QTest
from PyQt6.QtCore import Qt
from edifica_studio import Studio
import edifica_core as M,edifica_bundle as B
app=QApplication([])
fonts=Path(os.environ.get("WINDIR",r"C:\Windows"))/"Fonts"
for name in ("segoeui.ttf","segoeuib.ttf"):
 if (fonts/name).is_file():QFontDatabase.addApplicationFont(str(fonts/name))
app.setFont(QFont("Segoe UI",10))
w=Studio();w.show();app.processEvents()
e=Path(__file__).resolve().parent/'evidencias-r1';checks=[]
def check(name,v):assert v,name;checks.append(name)
def button(name):
 b=next(x for x in w.controls.findChildren(QPushButton) if x.text()==name and not x.isHidden())
 QTest.mouseClick(b,Qt.MouseButton.LeftButton);app.processEvents()
try:
 for i in range(4):
    QTest.mouseClick(w.tabs[i],Qt.MouseButton.LeftButton);app.processEvents();check('tab '+str(i),w.tab==i and w.canvas.width()>300 and w.tabs[i].property('active'))
 w.change_tab(0);app.processEvents()
 with patch('edifica_studio.dlg',return_value={'Nome':'Sala sintética','X1':100,'Y1':100,'X2':2400,'Y2':2000}):
    button('Comodo declarado')
 check('room inserted from real control',len(w.plan['rooms'])==1)
 check('room rendered',not w.grab().isNull())
 assert w.grab().save(str(e/'P14-R1-COMODO-QA.png'))
 before=M.dumps(w.plan)
 with tempfile.TemporaryDirectory() as d:
    f=Path(d)/'fixture.zip';w.change_tab(3);app.processEvents()
    with patch('edifica_studio.QFileDialog.getSaveFileName',return_value=(str(f),'ZIP')):
      button('Pacote com recibo')
    check('bundle exported by real control',f.is_file())
    check('bundle payload exact',M.dumps(B.load_path(f)[0])==before)
    w.plan=M.sample(3);w.refresh()
    with patch('edifica_studio.QFileDialog.getOpenFileName',return_value=(str(f),'ZIP')):w.open()
    check('native open restores plan and room',M.dumps(w.plan)==before)
    w.undo();check('undo after import',M.dumps(w.plan)==M.dumps(M.sample(3)))
    w.plan=M.loads(before);w.refresh()
    with patch('edifica_studio.QFileDialog.getSaveFileName',return_value=(str(f),'ZIP')),patch('edifica_studio.QMessageBox.warning') as warning:
      button('Pacote com recibo');check('no clobber export',warning.called and M.dumps(B.load_path(f)[0])==before)
 w.change_tab(2);w.section=1800;app.processEvents();check('section still renders',not w.grab().isNull())
 w.change_tab(3);app.processEvents();check('3d still renders',not w.grab().isNull())
 assert w.grab().save(str(e/'P14-R1-3D-QA.png'))
finally:w.close()
print(json.dumps({'passed':len(checks),'checks':checks,'offscreen':True,'screens':4,'fixture_only':True}))
