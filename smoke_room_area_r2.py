import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PyQt6.QtWidgets import QApplication,QMessageBox
from unittest.mock import patch
from edifica_studio import Studio
import edifica_core as M
app=QApplication([]);w=Studio()
w.plan=M.sample();w.plan["rooms"]=[{"id":"R1","name":"A","level":"L0","a":[0,0],"b":[2000,2000],"provenance":"user_declared_visual"},{"id":"R2","name":"B","level":"L0","a":[1000,1000],"b":[3000,3000],"provenance":"user_declared_visual"}];w.refresh()
assert "7.00 m²" in w.proof.text() and "1.00 m²" in w.proof.text()
with patch.object(QMessageBox,"information") as msg:
    w.review();assert "sum_level_union_m2" in msg.call_args.args[2]
assert w.plan["revision"]==0
w.close();print("GUI 4/4: area, sobrecontagem, relatório e revisão preservada")
