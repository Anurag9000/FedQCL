import sys,unittest
from pathlib import Path
from fractions import Fraction
from itertools import combinations
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"system"),str(ROOT/"scripts")]
from flcore.sync.sequential import update_scores
from flcore.sync.policies import Report,distance,central_peer_select
from research_methodologies import variants
from test_sync_policies import args,report
from flcore.sync.protocol import Controller

class Methodologies(unittest.TestCase):
    def test_inventory(self):
        v=variants()
        self.assertEqual(len(v),185530)
        self.assertEqual(len(set(x[0] for x in v)),len(v))
        self.assertFalse(any(x[0].startswith(("D08-","D36-")) for x in v))
        self.assertTrue(all(x[2] in ("M1","M2","M3") for x in v))
    def test_signed_multivariate_coordinates(self):
        import numpy as np
        from dataclasses import replace
        from flcore.sync.policies import Report
        from flcore.sync.tier_a_reports import make_layout
        from flcore.sync.shift_multivariate import vector,step
        a=Report(0,0,0,(0,1,2),(4.,0.,0.),kind="tier_a_gradients",space=make_layout([("a","current",2,"relative")],"fixed"),metric="tier_a",sample_count=4)
        b=replace(a,counts=(4.,1.,-1.));c=replace(a,counts=(4.,-1.,1.))
        np.testing.assert_allclose(vector(b,a),vector(c,a))
        np.testing.assert_allclose(vector(b,a,"signed"),-vector(c,a,"signed"))
        state={}
        for r in range(3):self.assertIsNone(step(state,vector(b,a,"signed"),r,0,"mewma","signed"))
        self.assertGreater(step(state,vector(c,a,"signed"),3,0,"mewma","signed"),0.)
    def test_screening_horizon_eligibility(self):
        from flcore.sync.sequential import screening_horizon_ok
        self.assertTrue(screening_horizon_ok(33,"dtw","bocpd"))
        self.assertFalse(screening_horizon_ok(33,"dtw","velocity",True))
        self.assertFalse(screening_horizon_ok(33,"dtw","bocpd",True))
        self.assertFalse(screening_horizon_ok(33,"dtw","variance_scan"))
        self.assertTrue(screening_horizon_ok(33,"dtw","bocpd",True,task_rounds=20))
        self.assertTrue(screening_horizon_ok(6,"default","variance_scan",True))
        self.assertFalse(screening_horizon_ok(134,"quantile_w1","variance_scan",True))
    def test_adwin_horizon_degeneracy(self):
        import math
        from flcore.sync.sequential import extra_step
        for n in range(4,11):
            self.assertGreater(min(math.sqrt(.5*(1/j+1/(n-j))*math.log(2*n/.05)) for j in range(2,n-1)),1.)
        state=None
        for value in [0.]*5+[1.]*5:state,score=extra_step("adwin",state,value,.1,.05)
        self.assertEqual(score,0.)

    def test_hurdle_controls_and_distinct_vector_views(self):
        index={v[0]:v[-1] for v in variants()}
        for method in ("M1","M2","M3"):
            for op in ("hurdle_quantile_w1","hurdle_quantile_w2"):
                for j,flag,value in ((1,"--sync-research-quantiles","11"),(2,"--sync-research-quantiles","41"),(36,"--sync-research-quantile-estimator","compact16"),(37,"--sync-research-quantile-estimator","compact32")):
                    flags=index[f"R{j:02d}-A102-{method}~{op}"]
                    self.assertEqual(flags[flags.index(flag)+1],value)
        for i in (74,159,200):
            self.assertNotIn(f"D20-A{i:02d}-M1",index)
        self.assertIn("D20-A169-M1~angular",index)
        self.assertIn("D20-A217-M1~js",index)

    def test_default_geometry_and_effective_control_registration(self):
        index={v[0]:v[-1] for v in variants()}
        for i in (2,6,18,21,50,74,79,96,97,98,100,103,107,108,109,115,116,117,134,173,174,175,181):
            self.assertIn(f"U11-A{i:02d}-M2",index)
        for i,counts in ((10,(4,6)),(57,(8,16)),(58,(8,16)),(74,(8,16))):
            for j,n in zip((3,4),counts):
                flags=index[f"R{j:02d}-A{i:02d}-M1"]
                self.assertEqual(flags[flags.index("--sync-observation-size")+1],str(n))
        for i in (166,167,168,179,180,182,183,185,186):
            for j in range(9,17):self.assertIn(f"R{j:02d}-A{i:02d}-M1",index)

    def test_new_effective_controls(self):
        index={v[0]:v[-1] for v in variants()}
        self.assertEqual(index["R03-A62-M1~gaussian_kl"][-3:],["8","--sync-min-observation","8"])
        self.assertIn("R05-A50-M2~lbp_hamming_w1",index)
        self.assertIn("R36-A195-M3~quantile_w1",index)
        self.assertIn("R37-A226-M1~quantile_w2",index)
        self.assertIn("D57-A167-M1~js",index)
        self.assertIn("D58-A102-M1~hurdle_quantile_w1",index)

    def test_observation_minimum(self):
        for ident,_,_,_,flags in variants():
            if "--sync-observation-size" in flags:
                n=int(flags[flags.index("--sync-observation-size")+1])
                m=int(flags[flags.index("--sync-min-observation")+1]) if "--sync-min-observation" in flags else 32
                self.assertLessEqual(m,n,ident)
    def test_all_generated_sync_arguments(self):
        import argparse
        from flcore.sync.config import add_arguments,validate
        from core_suite import CORE_RUNTIME_FLAGS,read_core_signal_entries
        from flcore.sync.comparison_registry import comparison_entries
        p=argparse.ArgumentParser()
        add_arguments(p)
        p.set_defaults(num_clients=5,hide_one_client=False,hidden_clients_per_round=0,model="resnet18",algorithm="FedAvg",times=1,prev=0,tasks=5,global_rounds=49,auto_break=False,client_drop_rate=0.,train_slow_rate=0.,send_slow_rate=0.,time_select=False,num_new_clients=0,privacy=False,memory_size=500,batch_size=13,memory_batch_size=13,local_epochs=5,few_shot=False)
        rows=read_core_signal_entries(True,include_research=True)
        configs=[(x["id"],x["policy"],x["flags"]) for x in [*rows,*comparison_entries(rows)]]
        configs.extend((i,p,f) for i,_,_,p,f in variants())
        for ident,policy,flags in configs:
            try:
                a=p.parse_args(["--sync-policy",policy,"--sync-er","--sync-local-capture","--sync-eval-split","validation",*CORE_RUNTIME_FLAGS,*flags])
                validate(a)
            except (ValueError,SystemExit) as e:self.fail(f"{ident}: {e}")
    def test_every_selector_resolves(self):
        from campaign_matrix import variants as signal_variants
        from research_methodologies import resolve_selector
        for ident,signal,mechanism,policy,flags in [*signal_variants(False,True)[:-1],*variants()]:
            row=resolve_selector(ident)
            self.assertIsNotNone(row,ident)
            self.assertEqual((row["signal"],row["method"],row["policy"],row["flags"]),(signal,mechanism,policy,flags))
        self.assertIsNone(resolve_selector("A999-M1"))
        self.assertIsNone(resolve_selector("A99-M1~sinkhorn"))
    def test_causal_filter(self):
        for mode in ("ewma","cusum","velocity"):
            state={}
            a=update_scores(state,{0:.1},{0:"a"},0,0,"own",mode)[0]
            b=update_scores(state,{0:.6},{0:"a"},1,0,"own",mode)[0]
            self.assertTrue(b>0)
            if a is not None:self.assertTrue(b>a)
            c=update_scores(state,{0:.1},{0:"b"},2,0,"own",mode)[0]
            self.assertEqual(a,c)
            self.assertIsNone(update_scores(state,{0:None},{0:"b"},3,0,"own",mode)[0])
            self.assertEqual(a,update_scores(state,{0:.1},{0:"b"},4,0,"own",mode)[0])
    def test_causal_warmup_calibration(self):
        state={}
        for r,s in enumerate((.1,.2,.3)):
            self.assertIsNone(update_scores(state,{0:s},{0:"fixed"},r,0,"own","ewma",calibration="warmup")[0])
        self.assertAlmostEqual(update_scores(state,{0:.2},{0:"fixed"},3,0,"own","ewma",calibration="warmup")[0],.5)
        self.assertGreater(update_scores(state,{0:.9},{0:"fixed"},4,0,"own","ewma",calibration="warmup")[0],.5)
        self.assertEqual(state[0]["warmup"],[.1,.2,.3])
        self.assertIsNone(update_scores(state,{0:.9},{0:"fixed"},6,0,"own","ewma",calibration="warmup")[0])
        self.assertEqual(state[0]["warmup"],[.9])
    def test_bocpd_and_eprocess(self):
        import math
        from flcore.sync.sequential import bocpd_step,betting_step
        p=bocpd_step(None,0)
        self.assertEqual(p,[(1.,1,2)])
        p=bocpd_step(p,1)
        # Reset predictive 1/2; old segment predictive 1/3.
        self.assertAlmostEqual(p[0][0],.05/(.05+.9/3))
        for bit in [0]*30+[1]*6:
            p=bocpd_step(p,bit)
            self.assertAlmostEqual(sum(v[0] for v in p),1.)
        logs=None
        for _ in range(30):logs,le=betting_step(logs,.15,.15)
        self.assertAlmostEqual(le,0.)
        for _ in range(30):logs,le=betting_step(logs,1.,.15)
        self.assertGreater(le,math.log(20))
        # Exact conditional mean of wealth after a Bernoulli null observation.
        _,lo=betting_step(None,0.,.15);_,hi=betting_step(None,1.,.15)
        self.assertAlmostEqual(.85*math.exp(lo)+.15*math.exp(hi),1.)
        for mode in ("bocpd","eprocess"):
            state={}
            for r in range(8):
                score=update_scores(state,{0:.7},{0:"same"},r,0,"own",mode)[0]
            self.assertTrue(0<=score<=1)
            self.assertIsNone(update_scores(state,{0:None},{0:"same"},8,0,"own",mode)[0])
    def test_controller_filter(self):
        a=args("own",sync_mode="fixed",sync_k=2,sync_score_filter="ewma",sync_score_alpha=.35,
               sync_score_baseline=.1,sync_score_allowance=.05)
        c=Controller(a,range(3))
        for r in range(3):
            rs={i:report(i,20+i*10+r,r) for i in range(3)}
            chosen=c.decide(r,rs)
            self.assertIn("raw_scores",c.decisions[-1])
            c.complete(r,rs,chosen,chosen)
        self.assertEqual(c.decisions[-1]["score_filter"],"ewma")
    def test_tail_risk_exact(self):
        ids=tuple(range(5))
        rs={i:Report(i,0,0,(0,1),(v,100-v)) for i,v in enumerate((0,10,25,70,100))}
        for objective in ("minimax","rms"):
            for k in range(1,6):
                def cost(s):
                    d=[min(float(distance(rs[i],rs[j])) for j in s) for i in ids if i not in s]
                    return ((max(d,default=0.) if objective=="minimax" else sum(x*x for x in d)),sum(d),s)
                got=central_peer_select(ids,{},(),rs,Fraction(1,10),k,objective=objective)
                expected=min(combinations(ids,k),key=cost)
                self.assertEqual(got,expected)
        with self.assertRaises(ValueError):central_peer_select(ids,{},(),rs,.1,None,objective="minimax")
if __name__=="__main__":unittest.main()
