import sys,unittest,tempfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"system"),str(ROOT/"scripts")]
from stream_design import domain_scores,domain_ids,DOMAINS
from shift_domain_campaign import ids,catalog,SELECTORS,SEEDS,SETTINGS
class Domains(unittest.TestCase):
    def test_domain_scores(self):
        rng=np.random.default_rng(7);x=rng.integers(0,256,size=(20,32,32,3),dtype=np.uint8);ii=np.arange(len(x))
        for name in DOMAINS:
            a=domain_scores(x,name);self.assertEqual(a.shape,(20,))
            self.assertTrue(np.array_equal(a,domain_scores(x[::-1],name)[::-1]))
            bins=domain_ids(ii,x,5,name)
            self.assertEqual(sorted(np.concatenate(bins).tolist()),ii.tolist())
            self.assertTrue(all(len(v)==4 for v in bins))
        self.assertEqual(domain_scores(x,"brightness").tolist(),x.astype(np.int64).sum((1,2,3)).tolist())
    def test_catalog(self):
        self.assertEqual(len(ids()),384)
        self.assertEqual(len(catalog()),8)
        from stream_design import validate_spec
        import json
        for entry in catalog():
            spec=json.loads((ROOT/entry["path"]).read_text())
            validate_spec(spec,5,5,10)
    def test_ledger(self):
        from campaign_matrix import build
        with tempfile.TemporaryDirectory() as d:
            jobs=build(Path(d)/"ledger.jsonl",comparison_axis=True,comparison_screen=True,shift_domain_screen=True)
            self.assertEqual({j["semantic_id"] for j in jobs if j["kind"]=="train"},ids())
            self.assertEqual(len(jobs),435)
if __name__=="__main__":unittest.main()
