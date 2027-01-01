import unittest, copy, math, json, os
from pathlib import Path
import edifica_core as M
class Tests(unittest.TestCase):
 def test_20_plants(self):
    for i in range(20):
      with self.subTest(i=i):
        p=M.sample(i);self.assertTrue(M.roundtrip(p)["identical"]);scene=M.build_scene(p);self.assertGreater(len(scene["mesh_refs"]),4)
        self.assertAlmostEqual(scene["dimensions"][0]["mm"],5000+100*i)
        self.assertEqual(any(x["ref"]=="CX" for x in scene["unresolved"]),i%5==4)
        self.assertEqual(M.loads(M.dumps(p)),p)
 def test_opening_cut(self):
    p=M.sample();m=M.build_scene(p)["mesh_refs"];w0=[x for x in m if x["ref"]=="W0"]
    for b in w0:
      xs=[v[0] for v in b["vertices"]];zs=[v[2] for v in b["vertices"]]
      self.assertFalse(min(xs)<950<max(xs) and min(zs)<1000<max(zs))
    self.assertTrue(any(min(v[0] for v in b["vertices"])<950<max(v[0] for v in b["vertices"]) and min(v[2] for v in b["vertices"])>=2100 for b in w0))
 def test_diagonal(self):
    p=M.sample();p["walls"][1]["b"]=[6000,3600];sc=M.build_scene(p);self.assertAlmostEqual(sc["dimensions"][1]["mm"],math.hypot(1000,3600))
 def test_bad_units(self):
    p=M.sample();p["units"]="m";self.assertRaises(ValueError,M.validate,p)
 def test_duplicate_ID(self):
    p=M.sample();p["walls"][1]["id"]=p["walls"][0]["id"];self.assertRaises(ValueError,M.validate,p)
 def test_opening_overlap(self):
    p=M.sample();a=copy.deepcopy(p["openings"][0]);a["id"]="new";p["openings"].append(a);self.assertRaises(ValueError,M.validate,p)
 def test_opening_outside(self):
    p=M.sample();p["openings"][0]["offset"]=99999;self.assertRaises(ValueError,M.validate,p)
 def test_unknown(self):
    p=M.sample();p["object_refs"][0]["kind"]="externo";p["walls"][0]["material"]="desconhecido";self.assertGreaterEqual(len(M.build_scene(p)["unresolved"]),2)
 def test_proposal_alignment(self):
    p=M.sample();p["walls"][1]["b"][0]+=10;p["constraints"].append({"id":"N","kind":"vertical","targets":["W1"],"tolerance":1});self.assertEqual(M.solve_subset(p)[-1]["state"],"incompatible");a=M.propose_alignment(p,"N");self.assertEqual(M.solve_subset(a)[-1]["state"],"ok");self.assertEqual(p["walls"][1]["b"][0],5010)
 def test_reject_unsafe_proposal(self):
    p=M.sample();p["constraints"].append({"id":"N","kind":"length","targets":["W0"],"value":500,"tolerance":1});self.assertRaises(ValueError,M.propose_alignment,p,"N");self.assertEqual(p["walls"][0]["b"][0],5000)
 def test_visual_overlap(self):
    p=M.sample();q=copy.deepcopy(p["object_refs"][0]);q["id"]="O3";p["object_refs"].append(q);self.assertTrue(any("sobreposição" in x["reason"] for x in M.build_scene(p)["unresolved"]))
 def test_export_obj_axes(self):
    p=M.sample();mesh=M.build_scene(p)["mesh_refs"];o=M.obj_text(p);actual=[[float(q) for q in x.split()[1:]] for x in o.splitlines() if x.startswith("v ")];self.assertEqual(len(actual),8*len(mesh));expect=[v for m in mesh for v in m["vertices"]]
    for a,b in zip(actual,expect):self.assertTrue(all(abs(x-y)<1e-5 for x,y in zip([a[0],-a[2],a[1]],b)))
 def test_svg(self):
    import xml.etree.ElementTree as ET
    svg=ET.fromstring(M.svg_text(M.sample(),"L0"));self.assertTrue(svg.attrib["width"].endswith("mm"))
 def test_quantity_visual(self):
    p=M.sample();q=M.quantities(p);self.assertAlmostEqual(q["wall_centerline_m"],17.2);self.assertAlmostEqual(q["wall_visual_face_m2"],17.2*2.8-.9*2.1-1.4);self.assertIn("visual",q["warning"])
 def test_finite(self):
    p=M.sample();p["walls"][0]["a"][0]=float("nan");self.assertRaises(ValueError,M.validate,p)
if __name__=="__main__":unittest.main(verbosity=2)
