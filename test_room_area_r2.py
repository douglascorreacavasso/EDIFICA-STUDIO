import unittest,copy,random
import edifica_core as M,edifica_bundle as B
def room(i,a,b,level="L0"):
    return {"id":"R"+str(i),"name":"Declared "+str(i),"level":level,"a":a,"b":b,"provenance":"user_declared_visual"}
class RoomAreaR2(unittest.TestCase):
    def test_overlaps(self):
        p=M.sample();p["rooms"]=[room(0,[0,0],[2000,2000]),room(1,[1000,1000],[3000,3000])]
        before=copy.deepcopy(p);r=M.room_area_summary(p)
        self.assertEqual(p,before);self.assertEqual(r["sum_declared_m2"],8)
        self.assertEqual(r["sum_level_union_m2"],7);self.assertEqual(r["duplicate_counted_m2"],1)
        self.assertFalse(r["inferred_room_boundaries"])
    def test_no_overlap_touch(self):
        p=M.sample();p["rooms"]=[room(0,[-1000,0],[0,1000]),room(1,[0,0],[1000,1000])]
        r=M.room_area_summary(p);self.assertEqual(r["sum_level_union_m2"],2);self.assertFalse(r["levels"][0]["overlap_detected"])
    def test_containment_and_triple(self):
        p=M.sample();p["rooms"]=[room(0,[0,0],[4000,4000]),room(1,[0,0],[1000,1000]),room(2,[0,0],[1000,1000])]
        r=M.room_area_summary(p);self.assertEqual(r["sum_level_union_m2"],16);self.assertEqual(r["duplicate_counted_m2"],2)
    def test_separate_levels(self):
        p=M.sample(1);p["rooms"]=[room(0,[0,0],[1000,2000]),room(1,[0,0],[1000,2000],"L1")]
        r=M.room_area_summary(p);self.assertEqual(r["sum_level_union_m2"],4);self.assertEqual(r["duplicate_counted_m2"],0)
    def test_empty_and_legacy_bundle(self):
        p=M.sample();r=M.quantities(p)["declared_room_area"];self.assertEqual(r["sum_level_union_m2"],0)
        raw=B.dump_bundle(p,"L0");q,proof=B.load_bundle(raw);self.assertEqual(M.dumps(p),M.dumps(q));self.assertFalse(proof["physical"])
    def test_grid_oracle_30(self):
        for seed in range(30):
            rng=random.Random(seed);p=M.sample();cells=set()
            for i in range(8):
                x,y=rng.randrange(-3,5),rng.randrange(-3,5);w,h=rng.randrange(1,5),rng.randrange(1,5)
                p["rooms"].append(room(i,[1000*x,1000*y],[1000*(x+w),1000*(y+h)]))
                cells.update((u,v) for u in range(x,x+w) for v in range(y,y+h))
            self.assertEqual(M.room_area_summary(p)["sum_level_union_m2"],len(cells))
if __name__=="__main__":unittest.main()
