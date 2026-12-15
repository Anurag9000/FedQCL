import sys,unittest,tempfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"system"),str(ROOT/"scripts")]
from flcore.sync.interventions import apply,codes,patch_margins,normalized,KINDS,MORPHOLOGIES,TEMPORAL,LOCAL,SHORTCUT,PROXY,observed_labels,strength
from intervention_campaign import ids,catalog
class Interventions(unittest.TestCase):
    def setUp(self):
        self.x=np.random.default_rng(5).integers(0,256,(32,3,32,32),dtype=np.uint8)
        self.norm={"mean":[.5071,.4867,.4408],"std":[.2675,.2565,.2761]}
        self.ids=np.arange(32);self.y=np.repeat(np.arange(2),16)
    def test_replay_determinism(self):
        x=normalized(self.x,self.norm)
        for k in KINDS:
            if k in (*MORPHOLOGIES,*TEMPORAL,*LOCAL,*SHORTCUT,*PROXY,"concept_cycle"):continue
            spec={"schema":1,"kind":k,"onset":5,"scope":"all_clients"}
            a,ra=apply(x,self.y,self.ids,self.norm,spec,42,0,1,6)
            b,rb=apply(x[::-1],self.y[::-1],self.ids[::-1],self.norm,spec,42,0,1,6)
            self.assertTrue(np.array_equal(a,b[::-1]),k);self.assertEqual(ra,rb,k)
            pre,_=apply(x,self.y,self.ids,self.norm,spec,42,0,1,0)
            if k not in ("covariance","parity"):self.assertTrue(np.array_equal(pre,x),k)
            if k not in ("clean","covariance","parity"):self.assertFalse(np.array_equal(a,x),k)
    def test_exact_patch_margins(self):
        for k in ("covariance","parity"):
            a,_=codes(self.ids,self.y,k,False,42,0,1,0)
            b,_=codes(self.ids,self.y,k,True,42,0,1,6)
            def counts(v):return {str(tuple(map(int,q))):int(n) for q,n in zip(*np.unique(v,axis=0,return_counts=True))}
            u,v=patch_margins(counts(a)),patch_margins(counts(b))
            self.assertEqual(u[0],v[0])
            if k=="parity":self.assertEqual(u[1],v[1]);self.assertEqual(len(counts(b)),4)
            else:self.assertNotEqual(u[1],v[1])
    def test_new_interventions(self):
        x=normalized(self.x,self.norm)
        for k in (*MORPHOLOGIES,*TEMPORAL,"concept_cycle"):
            spec={"schema":1,"kind":k,"onset":5,"scope":"all_clients"}
            for w in range(10):
                a,ra=apply(x,self.y,self.ids,self.norm,spec,42,0,1,w,2)
                b,rb=apply(x[::-1],self.y[::-1],self.ids[::-1],self.norm,spec,42,0,1,w,2)
                self.assertTrue(np.array_equal(a,b[::-1]),(k,w));self.assertEqual(ra,rb,(k,w))
                if k=="concept_cycle":
                    self.assertTrue(np.array_equal(a,x));self.assertTrue(np.array_equal(observed_labels(self.y,spec,0,w,2),self.y if w<5 else 1-self.y))
                elif k in MORPHOLOGIES and strength(spec,w)==0:self.assertTrue(np.array_equal(a,x))
        a,b=[{"kind":k,"onset":5} for k in TEMPORAL]
        self.assertEqual(sorted(strength(a,w) for w in range(5,10)),sorted(strength(b,w) for w in range(5,10)))
        self.assertNotEqual([strength(a,w) for w in range(10)],[strength(b,w) for w in range(10)])
    def test_local_and_shortcut(self):
        x=normalized(self.x,self.norm)
        for kind in (*LOCAL,*SHORTCUT,*PROXY):
            spec={"schema":1,"kind":kind,"onset":5,"scope":"all_clients"}
            for w in (0,6):
                a,ra=apply(x,self.y,self.ids,self.norm,spec,42,0,0,w,2)
                b,rb=apply(x[::-1],self.y[::-1],self.ids[::-1],self.norm,spec,42,0,0,w,2)
                self.assertTrue(np.array_equal(a,b[::-1]));self.assertEqual(ra,rb)
                if kind=="local_class_blur" and w==6:self.assertTrue(np.array_equal(a[self.y==1],x[self.y==1]))
        spec={"schema":1,"kind":"local_client_blur","onset":5,"scope":"all_clients"}
        a,r=apply(x,self.y,self.ids,self.norm,spec,42,0,1,6,2);self.assertTrue(np.array_equal(a,x));self.assertEqual(r["affected_samples"],0)
    def test_ledger(self):
        from campaign_matrix import build
        self.assertEqual(len(catalog()),27);self.assertEqual(len(ids()),864)
        with tempfile.TemporaryDirectory() as d:
            jobs=build(Path(d)/"ledger.jsonl",comparison_axis=True,comparison_screen=True,shift_domain_screen="interventions")
            self.assertEqual({j["semantic_id"] for j in jobs if j["kind"]=="train"},ids())
            self.assertEqual(len(jobs),1029)
if __name__=="__main__":unittest.main()
