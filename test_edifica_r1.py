import unittest, copy, io, json, zipfile, tempfile
from pathlib import Path
import edifica_core as M, edifica_bundle as B
def room(id='R0',a=[100,100],b=[2000,2000],level='L0'):
 return {'id':id,'level':level,'name':'Sala & estudo','a':a,'b':b,'provenance':'user_declared_visual'}
def obj(p,at,w=300,d=300,h=700):
 p['object_refs']=[{'id':'O0','level':'L0','kind':'mesa','at':at,'w':w,'d':d,'h':h,'material':'madeira'}];return p
def hits(p):
 return [q for q in M.build_scene(p)['unresolved'] if q.get('kind')=='object_wall_overlap']
class R1(unittest.TestCase):
 def test_legacy_json(self):
    p=M.sample();del p['rooms'];self.assertEqual(M.loads(json.dumps(p))['rooms'],[])
 def test_room_roundtrip(self):
    p=M.sample();p['rooms']=[room()];r=M.loads(M.dumps(p));self.assertEqual(r['rooms'][0]['name'],'Sala & estudo');self.assertEqual(M.build_scene(r)['room_refs'],r['rooms']);self.assertIn('Sala &amp; estudo',M.svg_text(r,'L0'))
 def test_room_invalid(self):
    for r in (room(a=[2,3],b=[1,4]),room(level='absent'),room(id='W0'),dict(room(),provenance='inferred')):
     p=M.sample();p['rooms']=[r];self.assertRaises(ValueError,M.validate,p)
 def test_room_overlap(self):
    p=M.sample();p['rooms']=[room(),room('R1',[1500,1500],[3000,3000])];self.assertTrue(any(x.get('kind')=='room_reference_overlap' for x in M.build_scene(p)['unresolved']))
    p['rooms'][1]['a']=[2000,100];p['rooms'][1]['b']=[3000,2000];self.assertFalse(any(x.get('kind')=='room_reference_overlap' for x in M.build_scene(p)['unresolved']))
 def test_wall_hit(self):
    self.assertTrue(hits(obj(M.sample(),[1700,-100])))
 def test_door_clear(self):
    self.assertFalse(hits(obj(M.sample(),[800,-100])))
 def test_door_tall_hit(self):
    self.assertTrue(hits(obj(M.sample(),[800,-100],h=2200)))
 def test_tangent_clear(self):
    self.assertFalse(hits(obj(M.sample(),[1700,75])))
 def test_diagonal(self):
    p=M.sample();p['walls']=[dict(p['walls'][0],a=[0,0],b=[5000,5000])];p['openings']=[];p['constraints']=[]
    self.assertTrue(hits(obj(p,[2500,2500])))
    self.assertFalse(hits(obj(p,[1000,4000])))
 def test_levels(self):
    p=M.sample();p['levels'].append({'id':'U','name':'Upper','z':3000,'height':2800});p=obj(p,[1700,-100]);p['object_refs'][0]['level']='U';self.assertFalse(hits(p))
 def test_svg_wall_bounds(self):
    import xml.etree.ElementTree as ET
    p=M.sample();p['walls'][0]['thickness']=2500;r=ET.fromstring(M.svg_text(p,'L0'));self.assertLess(float(r.attrib['viewBox'].split()[1]),-1250)
 def test_svg_bad_level(self):self.assertRaises(ValueError,M.svg_text,M.sample(),'unknown')
 def test_bundle_roundtrip(self):
    for i in range(20):
     p=M.sample(i);p['rooms']=[room()];b=B.dump_bundle(p,'L0');q,r=B.load_bundle(b);self.assertEqual(M.dumps(p),M.dumps(q));self.assertEqual(r['units'],'mm');self.assertFalse(r['physical'])
 def test_tampered_resealed_obj(self):
    raw=B.dump_bundle(M.sample(),'L0')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:vals={n:z.read(n) for n in z.namelist()}
    vals['cena.obj']+=b'# tamper\n';r=json.loads(vals['recibo.json']);r['files']['cena.obj']={'sha256':B.sha(vals['cena.obj']),'bytes':len(vals['cena.obj'])};vals['recibo.json']=B.canonical(r)
    b=io.BytesIO()
    with zipfile.ZipFile(b,'w') as z:
     for n,v in vals.items():z.writestr(n,v)
    self.assertRaises(ValueError,B.load_bundle,b.getvalue())
 def test_zip_unexpected_entry(self):
    b=io.BytesIO()
    with zipfile.ZipFile(b,'w') as z:z.writestr('../outside.txt','fake')
    self.assertRaises(ValueError,B.load_bundle,b.getvalue())
 def test_duplicate_json(self):self.assertRaises(ValueError,M.loads,'{"schema":"edifica.plan/1","schema":"edifica.plan/1"}')
 def test_path_and_no_reverse_inference(self):
    with tempfile.TemporaryDirectory() as d:
     p=Path(d)/'own.json';p.write_text(M.dumps(M.sample()),encoding='utf8');q,r=B.load_path(p);self.assertEqual(r['source'],'user_selected_unverified_json')
     self.assertRaises(ValueError,B.load_path,p.with_suffix('.obj'))
     self.assertRaises(ValueError,B.read_regular,Path(d),100)
if __name__=='__main__':unittest.main(verbosity=2)
