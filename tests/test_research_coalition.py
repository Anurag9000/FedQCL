import sys,unittest
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"system"),str(ROOT/"scripts")]
from flcore.sync.policies import Report,central_peer_select,distance
from flcore.sync.tier_a_reports import make_layout,blocks
from flcore.sync.research_coalition import aitchison_center,weighted_centroid,ensemble_score,task_reports
def report(i,kind,rows,weight=1):
    values=[];layout=[]
    for key,group,metric,support,v in rows:
        layout.append((key,group,len(v),metric));values.extend([support,*v])
    return Report(i,1,1,tuple(range(len(values))),tuple(values),kind=kind,metric="tier_a",space=make_layout(layout,"fixed"),sample_count=4,aggregation_weight=weight)
class Coalition(unittest.TestCase):
    def test_centroid(self):
        rs={i:report(i,"tier_a_distributions",[("current_labels","current","js",4,[v,1-v])]) for i,v in enumerate((0.,.5,1.))}
        self.assertEqual(central_peer_select(tuple(rs),{},(),rs,.1,1,objective="centroid_match"),(1,))
        self.assertEqual(central_peer_select(tuple(rs),{},(0,),rs,.1,1,objective="centroid_match"),(0,))
        q=weighted_centroid(list(rs.values()),rs[0])
        self.assertAlmostEqual(distance(q,rs[1]),0.)
    def test_barycenter(self):
        a=report(0,"tier_a_distributions",[("current_labels","current","js",4,[.8,.2,0.])])
        b=report(1,"tier_a_distributions",[("current_labels","current","js",4,[.5,.5,0.])])
        q=aitchison_center([a,b],a);self.assertTrue(q.valid())
        v=list(blocks(q))[0][-1];self.assertEqual(v[-1],0.)
        self.assertAlmostEqual(v[0],2/3,places=5)
    def test_tasks(self):
        rs={i:report(i,"tier_a_replay_loss",[("past_loss_0","past","unit_l1",4,[v]),("past_loss_1","past","unit_l1",4,[1-v])]) for i,v in enumerate((0.,.5,1.))}
        self.assertEqual(set(task_reports(rs[0])),{0,1})
        self.assertEqual(central_peer_select(tuple(rs),{},(),rs,.1,1,objective="worst_task"),(1,))
    def test_multiway_mixture_and_dispersion(self):
        from flcore.sync.research_coalition import multiway_match
        rs={i:report(i,"tier_a_distributions",[("current_labels","current","js",4,[v,1-v])]) for i,v in enumerate((0.,.5,1.))}
        for op in ("multiway_js_match","multiway_hellinger_match"):
            self.assertEqual(multiway_match(list(rs.values()),list(rs.values()),op),(0,0.))
            self.assertEqual(central_peer_select(tuple(rs),{},(),rs,.1,1,objective=op),(1,))
    def test_multiway_partial_support(self):
        from flcore.sync.research_coalition import multiway_match
        a=report(0,"tier_a_distributions",[("current_labels","current","js",4,[.5,.5]),("past","past","js",4,[.5,.5])])
        b=report(1,"tier_a_distributions",[("current_labels","current","js",4,[.5,.5]),("past","past","js",0,[0.,0.])])
        missing,d=multiway_match([a,b],[a],"multiway_js_match")
        self.assertEqual(missing,.5);self.assertAlmostEqual(d,0.)
    def test_ensemble(self):
        a=report(0,"tier_a_functional",[("task_1","current","js",2,[.9,.1,.1,.9])])
        b=report(1,"tier_a_functional",[("task_1","current","js",2,[.1,.9,.9,.1])])
        self.assertLess(ensemble_score([a],False),ensemble_score([b],False))
        self.assertEqual(central_peer_select((0,1),{},(),{0:a,1:b},.1,1,objective="ensemble_balanced"),(0,))
if __name__=="__main__":unittest.main()
