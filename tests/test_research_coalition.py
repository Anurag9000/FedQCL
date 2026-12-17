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
    def test_multiway_canonical_eligibility(self):
        from flcore.sync.research_coalition import supports_multiway
        from flcore.sync.comparison_registry import ORIGINAL_KINDS,native_operators,compatible_block
        from flcore.sync.expanded_registry import ALL_KINDS
        for i,kind in enumerate((*ORIGINAL_KINDS,*ALL_KINDS),1):
            ops=[op for op in ("default",*native_operators(i)) if supports_multiway(kind,op)]
            self.assertLessEqual(len(ops),1,kind)
            if "js" in native_operators(i) and i not in (2,6,21):
                self.assertEqual(ops,["js"],kind)
                self.assertTrue(any(compatible_block("js",m,kind) for m in ("js","tv","comparison_hist","comparison_probability_rows")))
    def test_hurdle_multiway_zero_mass(self):
        from flcore.sync.research_coalition import multiway_match
        from flcore.sync.comparators import wrap
        from types import SimpleNamespace
        a=report(0,"tier_a_ext_relu_hurdle",[("task_1","current","comparison_submass",4,[0.]*8)])
        b=report(1,"tier_a_ext_relu_hurdle",[("task_1","current","comparison_submass",4,[1.,*([0.]*7)])])
        args=SimpleNamespace(sync_comparison="hellinger_kantorovich",sync_comparison_view="native")
        a,b=[wrap(v,None,args) for v in (a,b)]
        for op in ("multiway_js_match","multiway_hellinger_match"):
            self.assertEqual(multiway_match([a,b],[a,b],op),(0.,0.))
            self.assertGreater(multiway_match([a,b],[a],op)[1],0.)

    def test_multiway_partial_support(self):
        from flcore.sync.research_coalition import multiway_match
        a=report(0,"tier_a_distributions",[("current_labels","current","js",4,[.5,.5]),("past","past","js",4,[.5,.5])])
        b=report(1,"tier_a_distributions",[("current_labels","current","js",4,[.5,.5]),("past","past","js",0,[0.,0.])])
        missing,d=multiway_match([a,b],[a],"multiway_js_match")
        self.assertEqual(missing,.5);self.assertAlmostEqual(d,0.)
    def test_native_task_slices_and_population_support(self):
        from flcore.sync.research_coalition import population_support_gap
        from flcore.sync.comparators import wrap
        from types import SimpleNamespace
        a=report(0,"tier_a_ext_true_class_margin",[("task_1","current","comparison_quantile_grid",4,list(np.linspace(0,1,21))),("task_0","past","comparison_quantile_grid",0,[0.]*21)])
        b=report(1,"tier_a_ext_true_class_margin",[("task_1","current","comparison_quantile_grid",4,list(np.linspace(0,1,21))),("task_0","past","comparison_quantile_grid",4,list(np.linspace(0,1,21)))])
        a=wrap(a,None,SimpleNamespace(sync_comparison="quantile_w1",sync_comparison_view="native"))
        b=wrap(b,None,SimpleNamespace(sync_comparison="quantile_w1",sync_comparison_view="native"))
        self.assertIn('"comparison":"quantile_w1"',task_reports(a)[1].space)
        self.assertAlmostEqual(population_support_gap([a,b],[a]),.25)
    def test_ensemble(self):
        a=report(0,"tier_a_functional",[("task_1","current","js",2,[.9,.1,.1,.9])])
        b=report(1,"tier_a_functional",[("task_1","current","js",2,[.1,.9,.9,.1])])
        self.assertLess(ensemble_score([a],False),ensemble_score([b],False))
        self.assertEqual(central_peer_select((0,1),{},(),{0:a,1:b},.1,1,objective="ensemble_balanced"),(0,))
if __name__=="__main__":unittest.main()
