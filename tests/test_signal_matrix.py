import sys,unittest
from pathlib import Path
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"system"),str(ROOT/"scripts")]
from core_suite import read_core_signal_entries
from flcore.sync.policies import Report,distance,bank_score
from flcore.sync.protocol import Controller
class SignalMatrix(unittest.TestCase):
    def test_exact_matrix(self):
        rows=read_core_signal_entries()
        self.assertEqual(len(rows),285)
        self.assertEqual(len({(x["signal"],x["method"]) for x in rows}),285)
        self.assertEqual(len({x["flags"][1] for x in rows}),95)
        for x in rows:
            self.assertIn({"M1":"last_sync","M2":"aggregate","M3":"central"}[x["method"]],x["flags"])
    def test_cka_gram_distance(self):
        a=Report(0,0,0,(0,1,2,3),(1.,0.,0.,0.),kind="cka",space="common",sample_count=32,metric="cka")
        b=Report(1,0,0,(0,1,2,3),(0.,0.,0.,1.),kind="cka",space="common",sample_count=32,metric="cka")
        self.assertAlmostEqual(distance(a,a),0.)
        self.assertAlmostEqual(distance(a,b),1.)
    def test_replay_composition_across_task_boundary(self):
        a=Report(0,1,9,(0,1,2),(5,5,0),kind="replay_composition")
        b=Report(0,2,10,(0,1,2),(2,2,6),kind="replay_composition")
        self.assertAlmostEqual(float(distance(a,b)),.6)
    def test_aggregate_bank_not_raw_reports(self):
        args=SimpleNamespace(sync_wire_format="binary",sync_policy="server",sync_bank_reference="aggregate",
            sync_bank_transfer="snapshot",sync_include_self=False,sync_bank_age=5,sync_history=5)
        ctl=Controller(args,[0,1,2])
        reports={0:Report(0,0,0,(0,1),(1,9)),1:Report(1,0,0,(0,1),(8,2)),2:Report(2,0,0,(0,1),(6,4))}
        ctl.ingest(reports,0,[0,1,2])
        ctl.deliver_bank(0,[0],"download")
        ref,=ctl.local[0].bank
        self.assertEqual(ref.client,-1);self.assertEqual(ref.counts,(14,6))
        self.assertEqual(ctl.transport.events[-1]["kind"],"BANK_AGGREGATE")
        self.assertAlmostEqual(float(bank_score(reports[0],[ref],1,kind="aggregate")[0]),.6)
    def test_tier_a_masked_pool_and_signed_distance(self):
        from flcore.sync.tier_a_reports import make_layout
        from flcore.sync.policies import pooled
        space=make_layout([("g","current",2,"relative"),("r","past",2,"relative")],"test")
        a=Report(0,1,0,tuple(range(6)),(2.,1.,0.,0.,0.,0.),kind="tier_a_gradients",space=space,sample_count=2,metric="tier_a")
        b=Report(1,1,0,tuple(range(6)),(6.,-1.,0.,3.,0.,1.),kind="tier_a_gradients",space=space,sample_count=9,metric="tier_a")
        self.assertAlmostEqual(distance(a,b),1.)
        ref=pooled([a,b],a)
        self.assertTrue(ref.valid())
        self.assertEqual(ref.counts,(8.,-.5,0.,3.,0.,1.))
    def test_tier_a_prototype_moments_and_probability_rows(self):
        from flcore.sync.tier_a_reports import make_layout
        from flcore.sync.policies import pooled
        sp=make_layout([("c","current",2,"moments")],"test")
        a=Report(0,0,0,(0,1,2),(1.,-1.,1.),kind="tier_a_features",space=sp,sample_count=1,metric="tier_a")
        b=Report(1,0,0,(0,1,2),(3.,1.,1.),kind="tier_a_features",space=sp,sample_count=3,metric="tier_a")
        self.assertEqual(pooled([a,b],a).counts,(4.,.5,1.))
        sp=make_layout([("p","current",4,"js")],"test")
        a=Report(0,0,0,tuple(range(5)),(2.,1.,0.,1.,0.),kind="tier_a_functional",space=sp,sample_count=2,metric="tier_a")
        b=Report(1,0,0,tuple(range(5)),(2.,1.,0.,0.,1.),kind="tier_a_functional",space=sp,sample_count=2,metric="tier_a")
        self.assertAlmostEqual(distance(a,b),.5)
    def test_current_and_historical_js_pooled_by_support(self):
        from flcore.sync.tier_a_reports import make_layout
        from flcore.sync.policies import pooled
        sp=make_layout([("now","current",2,"js"),("old","past",2,"js")],"test")
        a=Report(0,1,0,tuple(range(6)),(2.,1.,0.,0.,0.,0.),kind="tier_a_distributions",space=sp,sample_count=2,metric="tier_a")
        b=Report(1,1,0,tuple(range(6)),(6.,0.,1.,4.,.5,.5),kind="tier_a_distributions",space=sp,sample_count=10,metric="tier_a")
        self.assertAlmostEqual(distance(a,b),1.)
        self.assertEqual(pooled([a,b],a).counts,(8.,.25,.75,4.,.5,.5))
    def test_cached_update_source_age(self):
        from flcore.sync.tier_a_reports import make_layout
        sp=make_layout([("u","current",2,"relative")],"test")
        a=Report(0,1,6,(0,1,2),(1.,1.,0.),window="cached_update:1",kind="tier_a_cached_update",space=sp,sample_count=1,metric="tier_a")
        from dataclasses import replace
        b=replace(a,client=1,window="cached_update:5")
        self.assertEqual(bank_score(b,[a],7,age=5), (None,None))
    def test_unit_l1_distance(self):
        from flcore.sync.tier_a_reports import make_layout
        from dataclasses import replace
        sp=make_layout([("loss","past",2,"unit_l1")],"test")
        a=Report(0,1,1,(0,1,2),(3.,0.,1.),kind="tier_a_replay_loss",space=sp,sample_count=3,metric="tier_a")
        b=replace(a,counts=(3.,1.,0.))
        self.assertAlmostEqual(distance(a,b),1.)
        self.assertFalse(replace(a,counts=(3.,1.1,0.)).valid())
