import os,sys,json
from pathlib import Path
os.environ["QT_QPA_PLATFORM"]="offscreen"
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QFontDatabase, QFont
from PyQt6.QtTest import QTest
from PyQt6.QtCore import Qt
from edifica_studio import Studio
import edifica_core as M
app=QApplication([])
fonts=Path(os.environ.get("WINDIR",r"C:\Windows"))/"Fonts"
for name in ("segoeui.ttf","segoeuib.ttf"):
 if (fonts/name).is_file():QFontDatabase.addApplicationFont(str(fonts/name))
app.setFont(QFont("Segoe UI",10));w=Studio();w.show()
result=[]
for i in range(4):
 QTest.mouseClick(w.tabs[i],Qt.MouseButton.LeftButton);app.processEvents();assert w.tab==i;assert w.canvas.width()>300 and w.canvas.height()>250
 assert w.tabs[i].property("active") is True
 image=w.grab();assert not image.isNull()
 image.save(str(Path(__file__).parent/f"P14-T0{i+1}-QA.png"))
 result.append({"screen":i+1,"px":[image.width(),image.height()]})
w.section=1800;w.change_tab(2);app.processEvents();assert not w.grab().isNull();w.grab().save(str(Path(__file__).parent/"P14-T03-CORTE-QA.png"))
before=M.dumps(w.plan);w.mutate(lambda p:p["levels"].append({"id":"QA", "name":"Fixture QA","z":6000,"height":2800}));assert len(w.plan["levels"])==2;w.undo();assert M.dumps(w.plan)==before
w.close();print(json.dumps({"offscreen":True,"screens":result,"section":True}))
