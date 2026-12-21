"""Research signals: analytic checks, actual ResNet-18 reports and pooling."""
import copy,math,os,sys,unittest
from pathlib import Path
from types import SimpleNamespace
from dataclasses import replace
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"system"),str(ROOT/"scripts")]
from flcore.sync.research_registry import RESEARCH,RESEARCH_KINDS,research_operators
from flcore.sync.comparison_registry import native_operators
from flcore.sync.policies import distance,pooled
try:
    import torch
except ImportError:torch=None

class ResearchInventory(unittest.TestCase):
    def test_comparator_math(self):
        import numpy as np
        from flcore.sync.comparators import native_distance
        a=np.linspace(0,1,21);b=a+2
        for op in ("quantile_w1","quantile_w2"):
            self.assertAlmostEqual(native_distance(op,"a","comparison_quantile_grid",a,b,"tier_a_ext_weight_distribution"),2/3)
        self.assertAlmostEqual(native_distance("rank_spearman","a","relative",[1,2,3],[3,2,1],"tier_a_ext_class_selectivity"),1.)
        self.assertAlmostEqual(native_distance("rank_spearman","a","relative",[1,2,3],[10,20,30],"tier_a_ext_class_selectivity"),0.)
        self.assertIsNone(native_distance("rank_spearman","a","relative",[1,1,1],[1,2,3],"tier_a_ext_class_selectivity"))
        a=np.array([0.,0.,1.,0.,0.,1.]);b=np.array([1.,0.,2.,0.,0.,1.])
        for op in ("standardized_max","standardized_rms","shrinkage_mahalanobis"):
            self.assertGreater(native_distance(op,"a","covmom",a,b,"tier_a_ext_gradient_covariance"),0.)
        self.assertAlmostEqual(native_distance("shrinkage_bures","a","covmom",a,b,"tier_a_ext_gradient_covariance"),0.,places=6)
        p=np.array([.2,.3,.5]);q=np.array([.3,.2,.5])
        v=native_distance("aitchison","a","js",p,q,"tier_a_ext_confusion")
        self.assertGreater(v,0)
        self.assertAlmostEqual(v,native_distance("aitchison","a","js",q,p,"tier_a_ext_confusion"))
    def test_stable_ids(self):
        self.assertEqual([x["id"] for x in RESEARCH],["A"+str(i) for i in range(96,258)])
        self.assertEqual(len(set(RESEARCH_KINDS)),162)
        for i in range(96,258):
            from flcore.sync.comparison_registry import SHIFT_PAIRS,FOLLOWUP_PAIRS
            declared = (set(research_operators(i)) | set(SHIFT_PAIRS.get(i,()))
                        | set(FOLLOWUP_PAIRS.get(i,())))
            # The native registry also admits typed vector, covariance,
            # quantile, persistence, and conditional-histogram operators.
            self.assertLessEqual(declared, set(native_operators(i)))

@unittest.skipIf(torch is None,"torch unavailable")
class ResearchSignals(unittest.TestCase):
    def test_analytic(self):
        from flcore.sync.research_signals import directional_concentration,noise_components,target_alignment,moran,observed_history,twonn_logratio
        g=torch.tensor([[1.,0.],[-1.,0.]])
        self.assertAlmostEqual(float(directional_concentration(g)),0.)
        self.assertAlmostEqual(float(directional_concentration(g.abs())),1.)
        self.assertAlmostEqual(float(noise_components(g)[0]),1.)
        y=torch.tensor([0,0,1,1]);h=torch.nn.functional.one_hot(y).float()
        self.assertAlmostEqual(float(target_alignment(h,y)),1.,places=6)
        self.assertIsNone(target_alignment(h,torch.zeros(4,dtype=torch.long)))
        self.assertIsNone(moran(torch.ones(2,3,4,4)))
        self.assertIsNone(twonn_logratio(torch.zeros(5,3)))
        c=SimpleNamespace(signal_history={})
        observed_history(c,"a",0,torch.tensor([1,1]))
        state=observed_history(c,"a",1,torch.tensor([0,1]))
        self.assertEqual(state["counts"].tolist(),[1,0])
        observed_history(c,"a",1,torch.tensor([0,1]))
        state=observed_history(c,"a",3,torch.tensor([0,0]))
        self.assertEqual(state["counts"].tolist(),[1,0])
        self.assertEqual(state["observed_pairs"],1)

    def test_advanced_math(self):
        import numpy as np
        from flcore.sync.research_advanced import rips_bars,procrustes,dhsic,graph_energy,variogram
        points=np.array([[0.,0.],[1.,0.],[1.,1.],[0.,1.]])
        d=np.linalg.norm(points[:,None]-points[None,:],axis=2)
        bars=rips_bars(d)
        self.assertEqual(len(bars[0]),3)
        self.assertEqual(len(bars[1]),1)
        np.testing.assert_allclose(bars[1][0],(1.,math.sqrt(2)))
        x=torch.randn(12,5,dtype=torch.float64)
        q,_=torch.linalg.qr(torch.randn(5,5,dtype=torch.float64))
        self.assertLess(float(procrustes(x,x@q)[0]),1e-6)
        k=torch.ones(12,12,dtype=torch.float64)
        self.assertAlmostEqual(float(dhsic([k,k,k])),0.)
        self.assertIsNone(variogram(torch.ones(2,3,8,8)))
        self.assertIsNone(graph_energy(x,torch.zeros(12,dtype=torch.long)))

    def test_fold_and_er(self):
        from flcore.sync.research_functional import folded,er_step
        conv=torch.nn.Conv2d(3,4,3,padding=1,bias=False).eval()
        bn=torch.nn.BatchNorm2d(4).eval()
        with torch.no_grad():
            bn.running_mean.copy_(torch.arange(4.));bn.running_var.copy_(torch.arange(4.)+1)
            x=torch.randn(2,3,8,8);w,b=folded(conv,bn)
            self.assertTrue(torch.allclose(bn(conv(x)),torch.nn.functional.conv2d(x,w,b,padding=1),atol=1e-6))
        class Toy(torch.nn.Module):
            def __init__(self):
                super().__init__();self.shared=torch.nn.Linear(2,2);self.heads=torch.nn.ModuleList([torch.nn.Linear(2,2) for _ in range(2)])
            def forward(self,x,k):return self.heads[k](self.shared(x))
        m=Toy();x=torch.randn(4,2);y=torch.tensor([0,1,0,1]);train={0:(x,y),1:(x,y)}
        before={k:v.detach().clone() for k,v in m.named_parameters()}
        er_step(m,train,1,2,{"forward_examples":0,"backward_examples":0},.01,"head")
        self.assertTrue(torch.equal(before["shared.weight"],m.shared.weight))
        self.assertFalse(torch.equal(before["heads.1.weight"],m.heads[1].weight))

    def test_extract_compare_pool(self):
        from flcore.trainmodel.resnet import ResNet18_dpp
        from flcore.sync.signals import SignalExtractor
        from flcore.sync.comparators import wrap
        torch.set_num_threads(1);torch.manual_seed(19)
        # Same ResNet-18 architecture, tiny synthetic CIFAR-shaped fixtures.
        model=ResNet18_dpp(num_tasks=2,num_classes_per_task=2)
        data=[(torch.randn(3,32,32),torch.tensor(i%2)) for i in range(12)]
        c=SimpleNamespace(id=0,device=torch.device("cpu"),model=model,classes_per_task=2,num_tasks=2,
            task_memories={0:data},batch_size=4,current_samples=12,memory_size=12,signal_history={},memory_rounds={0:0})
        before={k:v.clone() for k,v in model.state_dict().items()}
        from flcore.sync.research_updates import CACHED_KINDS,capture,complete
        for entry,kind in zip(RESEARCH,RESEARCH_KINDS):
            i=int(entry["id"][1:]);ops=native_operators(i)
            ordinary=tuple(o for o in ops if o not in ("quantile_w1","quantile_w2","lower_tail_quantile","upper_tail_quantile"))
            grid=tuple(o for o in ops if o in ("quantile_w1","quantile_w2","lower_tail_quantile","upper_tail_quantile"))
            groups=[("default",)]
            from flcore.sync.comparison_registry import THIRTEENTH_AUDIT_PAIRS,PROBABILITY,CHI_OPERATORS,INFORMATION_OPERATORS
            if i in THIRTEENTH_AUDIT_PAIRS:
                prob=(*PROBABILITY,*CHI_OPERATORS,*INFORMATION_OPERATORS)
                # Group operators only when they consume an identical native
                # representation; robust and conventional location differ.
                if i==164:
                    groups.extend((o,) for o in ordinary if o not in prob)
                    groups.append(tuple(o for o in ordinary if o in prob))
                elif i in (168,183,186):
                    for o in ("profile_l1","profile_slope"):
                        if o in ordinary:groups.append((o,))
                    same=tuple(o for o in ordinary if o not in ("profile_l1","profile_slope"))
                    if same:groups.append(same)
                elif ordinary:groups.append(ordinary)
            elif i==125:
                # Angular/rank use the same per-stage comparison profile.
                # Canberra/Bray-Curtis use the native relative-update blocks;
                # extract that representation separately before wrapping it.
                profile=tuple(o for o in ordinary if o in ("angular","rank_spearman"))
                vector=tuple(o for o in ordinary if o in ("canberra","bray_curtis"))
                if profile:groups.append(profile)
                if vector:groups.append(vector)
            elif i==239:
                # Persistence curves and persistence images have different
                # layouts (132/66 versus 128 coordinates), so each curve
                # comparator needs its own report; the two image distances
                # share one profile representation.
                for op in ("persistence_landscape","betti_curve","persistence_silhouette"):
                    if op in ordinary:groups.append((op,))
                images=tuple(op for op in ordinary if op in ("persistence_image_l1","persistence_image_l2"))
                if images:groups.append(images)
            elif i in (102,136,138,154,159,164,169,170,171,172,177,178,184,188,191,192,194,199,200,202,203,205,209,210,212,217,218,219,220,230,231,232,237,243,246,247,250,252,140,226):groups.extend((op,) for op in ordinary)
            elif ordinary:groups.append(ordinary)
            if grid:groups.append(grid)
            for group in groups:
                op=group[0]
                with self.subTest(signal=entry["id"],op=op):
                    c.signal_history={}
                    args=SimpleNamespace(sync_signal=kind,sync_sketch_dim=4,seed=7,device="cpu",
                        sync_observation_size=12,sync_min_observation=1,sync_native_space=True,sync_history=6,
                        sync_comparison=op,sync_comparison_view="native",sync_bank_age=5,
                        dataset_manifest={"public_probe_per_class":2,"manifest_id":"test_public"})
                    ex=SignalExtractor(args,copy.deepcopy(model));ex.tier_a_anchor_ready=True
                    ex.tier_a_public_cache={k:torch.stack([data[j][0] for j in (0,2,1,3)]) for k in range(2)}
                    if i>=188:
                        args.dataset_manifest["public_probe_per_class"]=6
                        ex.tier_a_public_cache={k:torch.stack([data[j][0] for j in (0,2,4,6,8,10,1,3,5,7,9,11)]) for k in range(2)}
                    if kind in CACHED_KINDS:
                        # Exercise the real capture/cache path on completed, nonzero local updates.
                        c.model=copy.deepcopy(model)
                        for r in range(2):
                            costs={"seconds":0.,"forward_examples":0}
                            start=capture(ex,c,1,kind,costs)
                            with torch.no_grad():
                                next(c.model.parameters()).add_(.001*(r+1))
                            complete(ex,c,start,1,r,0,kind,costs)
                        a,cost=ex.before(c,data,None,1,2,0)
                        self.assertEqual(a.window,"research_update:1")
                        c.model=model
                    else:
                        if entry["name"]=="last_download_interpolation":
                            c.signal_history["last_download_state"]={k:v.clone() for k,v in model.state_dict().items()}
                        if entry["name"]=="historical_update_influence":
                            from flcore.sync.research_functional import cache_influence
                            c.model=copy.deepcopy(model);start=ex.snapshot(c)
                            with torch.no_grad():next(c.model.parameters()).add_(.001)
                            cache_influence(ex,c,start,1,0);c.model=model
                        if entry["name"]=="historical_update_influence":a,cost=ex.before(c,data,None,1,1,0)
                        else:
                            for r in range(2 if entry["name"] in ("anchor_forgetting_events","anchor_margin_erosion","anchor_learning_latency","temporal_activation_turnover","feature_birth_death") else 1):a,cost=ex.before(c,data,None,1,r,0)
                    if a is None and (i in (240,241,244,249,252,254,255,256,257) or (i==221 and op!="default") or (i==191 and op in ("principal_angles","chordal"))):
                        self.assertGreaterEqual(cost["forward_examples"],0);continue
                    self.assertIsNotNone(a);self.assertTrue(a.valid())
                    self.assertGreaterEqual(cost["seconds"],0)
                    if i==102 and op in ("hurdle_quantile_w1","hurdle_quantile_w2"):
                        from flcore.sync.tier_a_reports import blocks
                        for width,mode in ((11,"exact"),(41,"compact16")):
                            args.sync_research_quantiles=width;args.sync_research_quantile_estimator=mode
                            z,receipt=ex.before(c,data,None,1,2,0)
                            self.assertIsNotNone(z);self.assertTrue(z.valid())
                            self.assertTrue(all(n==width for _,_,n,metric,_,_ in blocks(z) if metric=="comparison_quantile_grid"))
                            if mode!="exact":self.assertIn("quantile_compactor",receipt)
                        args.sync_research_quantiles=21;args.sync_research_quantile_estimator="exact"
                    if i==187 and op=="default":
                        for ac,fm in (("cost_gain","mean"),("full","redundancy"),("full","rank_mean")):
                            args.sync_shift_acquisition=ac;args.sync_shift_fusion=fm
                            new,_=ex.before(c,data,None,1,0,0)
                            self.assertIsNotNone(new);self.assertTrue(new.valid())
                        args.sync_shift_acquisition="adaptive";args.sync_shift_fusion="mean"
                    for alt in group:
                        args.sync_comparison=alt
                        v=wrap(a,c,args)
                        self.assertIsNotNone(v,alt);self.assertTrue(v.valid(),alt)
                        b=replace(v,client=1)
                        score=distance(v,b)
                        if alt=="rank_spearman" and score is None:
                            # Constant ranks are undefined, even on self comparison.
                            from flcore.sync.tier_a_reports import blocks
                            self.assertTrue(all(len(set(row[-1]))<=1 for row in blocks(v) if row[-2]>0))
                        else:self.assertAlmostEqual(score,0.,places=6,msg=alt)
                        self.assertTrue(pooled([v,b],v).valid(),alt)
        self.assertTrue(all(torch.equal(v,model.state_dict()[k]) for k,v in before.items()))
if __name__=="__main__":unittest.main()
