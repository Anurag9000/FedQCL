"""Comparison-axis inventory, analytic distances and actual native-report views."""
import copy,json,math,os,sys,tempfile,unittest
from pathlib import Path
from dataclasses import replace
from types import SimpleNamespace
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"system"),str(ROOT/"scripts")]
from flcore.sync.comparison_registry import *
from flcore.sync.comparators import (measure,prob_distance,matrix_distance,vector,subspace,
    binary,trajectory,native_distance,wrap,sinkhorn_cost)
from flcore.sync.policies import Report,distance,pooled,central_peer_select,peer_select
from flcore.sync.tier_a_reports import make_layout
from core_suite import read_core_signal_entries
from campaign_matrix import variants,expected_ids,build

class ComparisonAxis(unittest.TestCase):
    def test_inventory(self):
        axes=json.loads((ROOT/"configs/sync/signal_operator_axes.json").read_text())
        self.assertEqual(tuple(axes["operators"]), OPERATORS)
        self.assertEqual(len(axes["signals"]), 257)
        self.assertEqual(len(OPERATORS),106)
        rows=read_core_signal_entries(include_research=True);alts=list(comparison_entries(rows))
        self.assertEqual(len(alts),8988)
        self.assertEqual(len({r["id"] for r in alts}),len(alts))
        self.assertEqual(len(variants(False,True)),9760)
        self.assertEqual(len(variants(True,True)),22772)
        self.assertEqual(len(expected_ids(True,True)),237715)
        self.assertEqual(len(expected_ids(True,False,("S14",42))),455425)
        self.assertEqual(set(OPERATORS),{r["comparison"] for r in alts})
        for row in alts:
            self.assertEqual(lookup_comparison_entry(row["id"],rows),row)
        self.assertNotIn("kl",native_operators(8))
        self.assertNotIn("dtw",native_operators(26))
        self.assertNotIn("ks",native_operators(6))
        self.assertNotIn("bures",native_operators(7))
        self.assertNotIn("sliced_wasserstein",native_operators(26))
        self.assertIn("ks",native_operators(26))
        self.assertIn("dtw",native_operators(33))
        # Exclusions must hold for every mechanism and direct selector lookup.
        self.assertEqual(len(DEFAULT_ONLY),12)
        for i in DEFAULT_ONLY:
            expected=set(FOLLOWUP_PAIRS.get(i,())) | set(HIST_MOMENT_PAIRS.get(i,()))
            if i in CHANNEL_QUANTILE_IDS:expected.update(CHANNEL_QUANTILE_OPS)
            if i in ORDERED_HIST_DISTRIBUTION_IDS:expected.update(ORDERED_HIST_DISTRIBUTION_OPS)
            expected.update(ALIGNED_VECTOR_METRICS.get(i,()))
            if i in KUIPER_HIST_IDS:expected.add("kuiper")
            if i in TYPED_SINKHORN_IDS:expected.add("sinkhorn")
            if i in CONDITIONAL_HIST_IDS:expected.update(CONDITIONAL_HIST_OPS)
            self.assertEqual(set(native_operators(i)),expected)
        for i in range(1,96):
            self.assertFalse(set(native_operators(i)) & RETIRED_OPERATORS)
        for i in (2,6,21):self.assertNotIn("js",native_operators(i))
        for i in (18,50,74,79):self.assertNotIn("tv",native_operators(i))
        for i in (2,6,18,21,43,50,74,79):
            self.assertNotIn("bray_curtis",native_operators(i))
        self.assertFalse(set(native_operators(43)) & set(HIST_OPS))
        self.assertFalse(set(native_operators(94)) & set(TIME))
        self.assertFalse(set(native_operators(55)) & set(DIRECT))
        self.assertEqual({i for i in range(1,96) if "sinkhorn" in native_operators(i)}, {i for i in (*SINKHORN_PILOTS,*TYPED_SINKHORN_IDS) if i<96})
        for row in read_core_signal_entries(True,include_research=True):
            i=int(row["id"].split("-")[0][1:])
            for op in ALL_OPERATORS:
                if op not in native_operators(i):
                    self.assertIsNone(lookup_comparison_entry(row["id"]+"~"+op,[row]))

    def test_materialized_screen(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"ledger.jsonl"
            jobs=build(path,comparison_axis=True,comparison_screen=True)
            train=[j for j in jobs if j["kind"]=="train"]
            self.assertEqual(len(train),237715)
            self.assertEqual(len(jobs),237722)
            self.assertEqual(sum(j["config"].get("scope")=="final_research_validation" for j in jobs),1)
            control=next(j for j in jobs if j["config"].get("scope")=="reparameterization_control")
            self.assertEqual(len(control["dependencies"]),1)
            source=next(j for j in jobs if j["id"]==control["dependencies"][0])
            self.assertEqual(source["config"]["policy"],"full")
            self.assertEqual(source["config"]["mechanism"],"baseline")
            self.assertEqual(sum(j["config"].get("scope")=="shift_synthetic_benchmark" for j in jobs),1)
            validation=next(j for j in jobs if j["config"].get("scope")=="research_synthetic_validation")
            analysis=next(j for j in jobs if j["config"].get("scope")=="controlled_comprehensive")
            self.assertIn(validation["id"],analysis["dependencies"])
            self.assertEqual(sum(j["config"]["mechanism"]=="baseline" for j in train),2)
            self.assertEqual({j["semantic_id"] for j in train},expected_ids(True,True))
            self.assertEqual(sum("--sync-comparison" in j["command"] for j in train),219786)
            self.assertEqual(sum("--sync-research-quantiles" in j["command"] for j in train),1188)
            self.assertEqual(sum("--sync-research-quantile-estimator" in j["command"] for j in train),396)
            from research_outcome_analysis import all_subset_selectors
            self.assertEqual({j["config"]["selector_id"] for j in train if j["config"].get("all_subsets")},
                             set(all_subset_selectors()))
            self.assertTrue(all(j["config"]["selection_mode"]=="fixed" for j in train))

    def test_second_audit_probability_views(self):
        # Nonidentical ordered rows: compare each native histogram separately.
        a=np.array([.5,.5,0,0,0,0,0,0]);b=np.array([.25,.75,0,0,0,0,0,0])
        c=np.array([0,0,0,0,0,0,.8,.2]);d=np.array([0,0,0,0,0,0,.4,.6])
        for op in CHI_OPERATORS:
            expected=(prob_distance(op,a,b)+prob_distance(op,c,d))/2
            self.assertAlmostEqual(native_distance(op,"fixture","comparison_hist",np.r_[a,c],np.r_[b,d],"tier_a_features"),expected)
            self.assertAlmostEqual(prob_distance(op,a,a),0.)
        self.assertAlmostEqual(prob_distance("pearson_chi2",a,b),(.25**2/(.25+1e-8)+.25**2/(.75+1e-8))/(1+.25**2/(.25+1e-8)+.25**2/(.75+1e-8)))
        self.assertNotAlmostEqual(prob_distance("pearson_chi2",a,b),prob_distance("pearson_chi2",b,a))

    def test_geometry_specific_transport(self):
        # Adjacent periodic bins wrap around; intensity and bit labels use
        # their genuine ground geometry.
        a=np.eye(8)[0];b=np.eye(8)[7]
        self.assertAlmostEqual(native_distance("circular_w2","x","tv",a,b,"tier_a_ext_edge_orientation"),1/9)
        a=np.eye(256)[0];b=np.eye(256)[128]
        self.assertAlmostEqual(native_distance("lbp_hamming_w1","x","tv",a,b,"tier_a_ext_local_binary_texture"),1/9)
        a=np.eye(64)[0];b=np.eye(64)[16]
        self.assertAlmostEqual(native_distance("copula_w2","x","tv",a,b,"tier_a_ext_copula"),.2)
        q=np.zeros(10);v=np.tile([1.,3.],5)
        self.assertAlmostEqual(native_distance("max_sliced_wasserstein2","x","comparison_quantiles",q,v,"tier_a_ext_sliced_wasserstein"),.75)
        self.assertAlmostEqual(native_distance("sliced_wasserstein2","x","comparison_quantiles",q,v,"tier_a_ext_sliced_wasserstein"),np.sqrt(5)/(1+np.sqrt(5)))

    def test_exact_matching_and_graph_effect(self):
        from flcore.sync.graph_statistics import minimum_matching_edges,generalized_edge_count,pairwise
        d=pairwise(np.array([[0.],[1.],[8.],[9.]]))
        edges=minimum_matching_edges(d)
        self.assertEqual({(u,v) for u,v,_ in edges},{(0,1),(2,3)})
        effect=generalized_edge_count(edges,[True,True,False,False])
        np.testing.assert_allclose(effect,[.5,.5,2.],atol=1e-7)
        self.assertAlmostEqual(native_distance("exact_crossmatch","x","relative",[.25,-1.],[.75,1.],"tier_a_ext_reference_mst_crossmatch"),.5*(.5+2/3))

    def test_kernel_and_tail_geometry(self):
        a=np.eye(8)[0];b=np.eye(8)[1];z=np.arange(8.)[:,None]
        for op,sim in (("gaussian_mmd",math.exp(-2)),("laplacian_mmd",math.exp(-2))):
            expected=math.sqrt(2*(1-sim))
            self.assertAlmostEqual(measure(op,a,b,z),expected/(1+expected))
        a=np.eye(64)[0];b=np.eye(64)[63]
        self.assertAlmostEqual(native_distance("copula_tail_coexceedance","x","tv",a,b,"tier_a_ext_copula"),1.)
    def test_structured_profile_math(self):
        a=np.array([0.,.1,.2]);b=np.array([0.,.2,.4])
        self.assertAlmostEqual(native_distance("profile_l1","x","comparison_profile",a,b,"tier_a_ext_intervention_dose_response"),.1/1.1)
        self.assertAlmostEqual(native_distance("profile_slope","x","comparison_profile",a,b,"tier_a_ext_intervention_dose_response"),.4/1.4)
        self.assertAlmostEqual(native_distance("phase_contrast","x","comparison_profile",np.zeros(4),np.ones(4),"tier_a_ext_downsampling_phase_sensitivity"),0.)
        self.assertGreater(native_distance("robust_standardized_rms","x","comparison_location_scale",[0.,1.],[1.,1.],"tier_a_ext_median_of_means_location"),0.)
    def test_ordered_histogram_moment_model(self):
        p = [.5, .5, 0, 0, 0, 0, 0, 0]
        q = [0, 0, 0, 0, .5, .5, 0, 0]
        signal = "tier_a_ext_population_activity"
        expected = 2.625 / math.sqrt((.5625 + .0625) / 2 + 1e-5)
        score = native_distance("standardized_rms", "x", "comparison_hist", p, q, signal)
        self.assertAlmostEqual(score, expected / (1 + expected))
        forward = native_distance("gaussian_kl", "x", "comparison_hist", p, q, signal)
        reverse = native_distance("gaussian_kl", "x", "comparison_hist", q, p, signal)
        self.assertGreater(forward, reverse)
        self.assertIsNone(native_distance("standardized_rms", "x", "relative", p, q, signal))

    def test_aligned_vectors_keep_mean_and_covariance_separate(self):
        gradient = "tier_a_ext_uniform_target_gradient"
        self.assertAlmostEqual(native_distance("canberra", "x", "relative", [0, 1], [1, 1], gradient), .5)
        self.assertAlmostEqual(native_distance("bray_curtis", "x", "relative", [0, 1], [1, 1], gradient), 1/3)
        self.assertIsNone(native_distance("bray_curtis", "x", "covmom", [0, 1], [1, 1], gradient))
        response = "tier_a_ext_reference_interpolation_barrier"
        self.assertTrue(compatible_block("canberra", "comparison_profile", response))
        self.assertFalse(compatible_block("canberra", "relative", response))

    def test_marginal_quantile_channels(self):
        shape = "comparison_quantile_rows"
        signal = "tier_a_features"
        zeros = np.zeros(42)
        values = np.r_[np.linspace(0, 1, 21), np.zeros(21)]
        w1 = native_distance("quantile_w1", "x", shape, zeros, values, signal)
        self.assertAlmostEqual(w1, 1/6)
        upper = native_distance("upper_tail_quantile", "x", shape, zeros, values, signal)
        lower = native_distance("lower_tail_quantile", "x", shape, zeros, values, signal)
        self.assertGreater(upper, w1)
        self.assertLess(lower, w1)
        self.assertFalse(compatible_block("quantile_w1", "comparison_hist", signal))

    def test_conditioned_distribution_layouts(self):
        pit = "tier_a_ext_conditional_quantile_residual"
        left, right = np.eye(10)[0], np.eye(10)[9]
        distance = native_distance("conditional_energy", "x", "tv", left, right, pit)
        expected = math.sqrt(1.8)
        self.assertAlmostEqual(distance, expected / (1 + expected))
        self.assertGreater(native_distance("conditional_mmd", "x", "tv", left, right, pit), 0)
        signal = "tier_a_ext_loss_conditioned_gradient"
        self.assertTrue(compatible_block("affine_invariant", "covmom", signal))
        self.assertFalse(compatible_block("affine_invariant", "moments", signal))
        self.assertTrue(compatible_block("conditional_energy", "comparison_hist", signal))

    def test_fisher_gaussian_comparisons_use_covariance(self):
        signal = "tier_a_ext_model_fisher"
        for op in ("gaussian_kl", "gaussian_jeffreys", "gaussian_ot"):
            self.assertGreater(native_distance(op, "x", "covmom", [0., 1.], [0., 2.], signal), 0)
        self.assertFalse(compatible_block("mahalanobis", "covmom", signal))
        self.assertTrue(compatible_block("bures", "comparison_psd", "tier_a_ext_gradient_subspace"))

    def test_vector_groups_do_not_mix_location_and_scale(self):
        signal = "tier_a_ext_heldout_projection_drift"
        x, y = [1., 100.], [2., 100.]
        for op in ("canberra", "bray_curtis"):
            score = native_distance(op, "x", "comparison_location_scale", x, y, signal)
            self.assertAlmostEqual(score, 1/6)
        self.assertFalse(compatible_block("profile_l1", "relative", "tier_a_ext_batchnorm_state_substitution"))

    def test_probability_and_distribution(self):
        p=np.array([.7,.2,.1]);q=np.array([.2,.3,.5])
        for op in PROBABILITY:
            self.assertAlmostEqual(prob_distance(op,p,p),0.,places=7)
            self.assertGreater(prob_distance(op,p,q),0.)
            if op not in ASYMMETRIC:self.assertAlmostEqual(prob_distance(op,p,q),prob_distance(op,q,p))
        self.assertNotAlmostEqual(prob_distance("kl",p,q),prob_distance("kl",q,p))
        self.assertNotAlmostEqual(prob_distance("renyi",p,q),prob_distance("renyi",q,p))
        z=np.array([[0.],[1.],[2.]])
        a=np.array([1.,0.,0.]);b=np.array([0.,0.,1.])
        self.assertAlmostEqual(measure("ks",a,b,z),1.)
        self.assertAlmostEqual(measure("w1",a,b,z),2/3)
        self.assertAlmostEqual(measure("w2",a,b,z),2/3)
        self.assertAlmostEqual(measure("sinkhorn",a,b,z),4/5)
        for op in CDF+TRANSPORT+KERNEL+SUPPORT+("mahalanobis",):
            self.assertAlmostEqual(measure(op,p,p,z),0.,places=7)
            self.assertTrue(0<=measure(op,p,q,z)<=1)
        # Unequal and near-singular histograms must converge, not normalize NaN.
        c=(z-z.T)**2
        self.assertTrue(math.isfinite(sinkhorn_cost(p,q,c)))

    def test_matrix_subspace_binary_time(self):
        a=np.diag([1.,4.]);b=np.diag([4.,9.]);u=np.zeros(2);v=np.ones(2)
        self.assertAlmostEqual(matrix_distance("bures",u,a,u,b),math.sqrt(2)/(1+math.sqrt(2)))
        self.assertAlmostEqual(matrix_distance("gaussian_ot",u,a,v,b),2/3)
        for op in MATRIX+("gaussian_ot","mahalanobis"):
            self.assertAlmostEqual(matrix_distance(op,u,a,u,a),0.,places=6)
            self.assertTrue(0<=matrix_distance(op,u,a,v,b)<=1)
        x=np.diag([1.,0.]);y=np.diag([0.,1.])
        for op in SUBSPACE:self.assertAlmostEqual(subspace(op,x,y),1.)
        self.assertIsNone(subspace("principal_angles",np.eye(2),x))
        x=np.array([1.,0.,1.,0.]);y=np.array([1.,1.,0.,0.])
        self.assertAlmostEqual(binary("hamming",x,y),.5)
        self.assertAlmostEqual(binary("jaccard",x,y),2/3)
        self.assertAlmostEqual(binary("dice",x,y),.5)
        for op in TIME:
            a=np.array([[0.],[1.],[2.]]);b=np.array([[2.],[1.],[0.]])
            self.assertEqual(trajectory(op,a,a),0.)
            self.assertGreater(trajectory(op,a,b),0.)
        for op in DIRECT:self.assertEqual(vector(op,np.zeros(3),np.zeros(3)),0.)

    def test_directed_m3_and_pooling(self):
        values=[[.8,.1,.1],[.1,.8,.1],[.4,.4,.2],[.01,.01,.98]]
        for op in ASYMMETRIC:
            args=SimpleNamespace(sync_comparison=op,sync_comparison_view="native")
            rs={}
            for i,v in enumerate(values):
                a=Report(i,0,0,(0,1,2,3),(10.,*v),kind="tier_a_distributions",metric="tier_a",
                         space=make_layout([("labels","current",3,"js")],"fixed"),sample_count=10)
                rs[i]=wrap(a,None,args)
            ids=tuple(rs)
            self.assertNotAlmostEqual(distance(rs[0],rs[3]),distance(rs[3],rs[0]))
            for k in (None,1,2,3,4):
                self.assertEqual(central_peer_select(ids,{},(),rs,.1,k),
                                 peer_select(ids,{},(),rs,.1,k))
            pooled_report=pooled([rs[0],rs[1]],rs[0])
            np.testing.assert_allclose(pooled_report.counts,(20.,.45,.45,.1))
            self.assertTrue(pooled_report.valid())

    @unittest.skipUnless(os.getenv("FEDQCL_COMPARISON_TRAINING_TEST")=="1","actual extractor tests require training profile")
    def test_conditional_transport_and_topology_views(self):
        import torch
        from flcore.sync.signals import SignalExtractor
        from flcore.sync.tier_a_reports import blocks
        from flcore.trainmodel.resnet import ResNet18_dpp

        torch.set_num_threads(1)
        torch.manual_seed(19)
        device=torch.device(os.getenv("FEDQCL_COMPARISON_TEST_DEVICE","cpu"))
        model=ResNet18_dpp(num_tasks=2,num_classes_per_task=2).to(device)
        data=[(torch.randn(3,16,16),torch.tensor(i%2)) for i in range(16)]
        client=SimpleNamespace(id=0,device=device,model=model,classes_per_task=2,
            num_tasks=2,task_memories={0:data},batch_size=4,current_samples=16,memory_size=16,
            signal_history={},memory_rounds={0:0})
        expected={21:CONDITIONAL_HIST_OPS,50:("sinkhorn",),74:("sinkhorn",),
            136:PERSISTENCE_IMAGE_OPS,164:CONDITIONAL_HIST_OPS,166:CONDITIONAL_HIST_OPS,
            176:("sinkhorn",),239:PERSISTENCE_CURVE_METRICS}
        exercised=set()
        for row in read_core_signal_entries(include_research=True):
            if row["method"]!="M1":
                continue
            signal=int(row["id"].split("-")[0][1:])
            for operator in expected.get(signal,()):
                with self.subTest(signal=signal,operator=operator):
                    client.signal_history={}
                    args=SimpleNamespace(sync_signal=row["flags"][1],sync_sketch_dim=4,seed=7,device=str(device),
                        sync_observation_size=16,sync_min_observation=1,sync_native_space=True,sync_history=6,
                        sync_comparison=operator,sync_comparison_view="native",sync_bank_age=5,
                        dataset_manifest={"public_probe_per_class":4,"manifest_id":"test_public"})
                    extractor=SignalExtractor(args,copy.deepcopy(model))
                    extractor.tier_a_anchor_ready=True
                    reference=torch.stack([data[j][0] for j in (0,2,4,6,1,3,5,7)])
                    extractor.tier_a_public_cache={0:reference,1:reference}
                    report,_=extractor.before(client,data,None,1,0,0)
                    self.assertIsNotNone(report)
                    self.assertTrue(report.valid())
                    other=replace(report,client=1)
                    self.assertEqual(distance(report,other),0)
                    self.assertTrue(pooled([report,other],report).valid())
                    name,_,width,metric,_,_=next(block for block in blocks(report) if block[-2])
                    a=np.eye(2,width)[0]
                    b=np.eye(2,width)[1]
                    self.assertGreater(native_distance(operator,name,metric,a,b,report.kind),0)
                    exercised.add((signal,operator))
        self.assertEqual(exercised,{(signal,op) for signal,ops in expected.items() for op in ops})

    @unittest.skipUnless(os.getenv("FEDQCL_COMPARISON_TRAINING_TEST")=="1","actual extractor tests require training profile")
    def test_all_special_native_views(self):
        import torch
        from flcore.trainmodel.resnet import ResNet18_dpp
        from flcore.sync.signals import SignalExtractor
        torch.set_num_threads(1);torch.manual_seed(19)
        model=ResNet18_dpp(num_tasks=2,num_classes_per_task=2)
        data=[(torch.randn(3,8,8),torch.tensor(i%2)) for i in range(16)]
        c=SimpleNamespace(id=0,device=torch.device("cpu"),model=model,classes_per_task=2,num_tasks=2,
            task_memories={0:data},batch_size=4,current_samples=16,memory_size=16,signal_history={},memory_rounds={0:0})
        for row in read_core_signal_entries():
            if row["method"]!="M1":continue
            i=int(row["id"][1:3]);groups=[]
            if i in HIST_IDS:
                ops=[op for op in HIST_OPS if i!=1 or op not in ("gaussian_ot","mahalanobis",*GAUSSIAN_DIVERGENCES)]
                groups.append(("ks",ops))
            if i in KUIPER_HIST_IDS:groups.append(("kuiper",("kuiper",)))
            if i in CHANNEL_QUANTILE_IDS:groups.append(("quantile_w1",CHANNEL_QUANTILE_OPS))
            if i in PROB_IDS:groups.append(("kl",PROBABILITY))
            if i==74:groups.append(("copula_mmd",("copula_mmd","copula_w1")))
            if i in (84,85):groups.append(("ks",("ks","cvm","anderson_darling","w1","w2","energy")))
            if i==85:groups.append(("quantile_w1",("quantile_w1","quantile_w2")))
            if i==86:groups.append(("bures",MATRIX))
            if i==92:groups.extend((op,(op,)) for op in ("graph_diffusion","graph_heat_trace"))
            if i in COV_IDS:groups.append(("bures",MATRIX+("gaussian_ot","mahalanobis",*GAUSSIAN_DIVERGENCES)))
            if i in STANDARDIZED_IDS:groups.append(("standardized_max",("standardized_max","standardized_rms","shrinkage_bures","shrinkage_mahalanobis")))
            if i==21:groups.append(("aitchison",("aitchison",)))
            if i in PSD_IDS or i in (86,91):groups.append(("bures",MATRIX+("shrinkage_bures",)))
            if i in SUBSPACE_IDS:groups.append(("principal_angles",SUBSPACE))
            if i in BINARY_IDS:groups.append(("hamming",BINARY))
            if i in TIME_IDS:groups.append(("dtw",TIME))
            if i in QUANTILE_IDS:groups.append(("sliced_wasserstein",QUANTILE_OPS))
            if i in RFF_IDS:groups.append(("multiscale_mmd",("multiscale_mmd","conditional_mmd")))
            from flcore.sync.comparison_registry import TWELFTH_AUDIT_PAIRS
            if i in TWELFTH_AUDIT_PAIRS:
                if i in (14,29):groups.append(("quantile_w1",TWELFTH_AUDIT_PAIRS[i]))
                elif i==49:groups.extend((("quantile_w1",("quantile_w1","quantile_w2","upper_tail_quantile","lower_tail_quantile")),("kl",PROBABILITY+CHI_OPERATORS+INFORMATION_OPERATORS)))
                elif i==80:
                    groups.extend((("gaussian_kl",("gaussian_kl","gaussian_jeffreys","gaussian_ot","standardized_rms")),("quantile_w1",("quantile_w1","quantile_w2","upper_tail_quantile","lower_tail_quantile")),("kl",tuple(o for o in TWELFTH_AUDIT_PAIRS[i] if o not in ("gaussian_kl","gaussian_jeffreys","gaussian_ot","standardized_rms","quantile_w1","quantile_w2","upper_tail_quantile","lower_tail_quantile")))))
                elif i==65:groups.extend((("kl",tuple(o for o in TWELFTH_AUDIT_PAIRS[i] if o!="profile_l1")),("profile_l1",("profile_l1",))))
                else:groups.append((TWELFTH_AUDIT_PAIRS[i][0],TWELFTH_AUDIT_PAIRS[i]))
            for representative,ops in groups:
                ops=[op for op in ops if op in native_operators(i)]
                if not ops:continue
                if representative not in ops:representative=ops[0]
                with self.subTest(signal=row["id"],view=representative):
                    c.signal_history={}
                    args=SimpleNamespace(sync_signal=row["flags"][1],sync_sketch_dim=4,seed=7,device="cpu",
                        sync_observation_size=16,sync_min_observation=1,sync_native_space=True,sync_history=6,
                        sync_comparison=representative,sync_comparison_view="native",sync_bank_age=5,
                        dataset_manifest={"public_probe_per_class":2,"manifest_id":"test_public"})
                    ex=SignalExtractor(args,copy.deepcopy(model));ex.tier_a_anchor_ready=True
                    ex.tier_a_public_cache={k:torch.stack([data[j][0] for j in (0,2,1,3)]) for k in range(2)}
                    for r in range(6 if i in TIME_IDS else 1):a,_=ex.before(c,data,None,1,r,0)
                    self.assertIsNotNone(a);self.assertTrue(a.valid())
                    for op in ops:
                        args.sync_comparison=op
                        v=wrap(a,c,args)
                        self.assertIsNotNone(v,op);self.assertTrue(v.valid(),op)
                        b=replace(v,client=1)
                        self.assertAlmostEqual(distance(v,b),0.,places=6,msg=op)
                        self.assertTrue(pooled([v,b],v).valid(),op)
if __name__=="__main__":unittest.main()
