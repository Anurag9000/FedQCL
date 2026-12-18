"""Immutable comprehensive controlled-stream experiment matrix."""
import hashlib,json,sys,subprocess
from pathlib import Path
from itertools import product
from core_suite import read_core_signal_entries,CORE_RUNTIME_FLAGS,PUBLIC_PROBE_PER_CLASS,CORE_SIGNAL_COUNT,SCREEN_COUNT,COMPACT_PRIMARY_COUNT,COMPACT_TRAIN_COUNT,COMPACT_JOB_COUNT,EXHAUSTIVE_TRAIN_COUNT
from selector_naming import canonical_selector_name,selector_dimensions
ROOT=Path(__file__).resolve().parents[1]
CATALOG=ROOT/"configs/sync/campaign.json"
BASELINES={"B-RANDOM":"random","B-OLDEST":"oldest","B-FULL":"full"}
DETAILS=("regime_metrics","round_metrics","signal_comparisons","counterfactual_metrics","transition_response","optimization_comparisons","omission_comparisons")
OUTPUTS=("matrix.csv","matrix.json","matched_baseline_deltas.csv","seed_summary.csv","ground_truth_settings.csv","effectiveness.png","threshold_tradeoff.csv","threshold_tradeoff.png","learning_vs_bytes.jsonl","target_accuracy_bytes.jsonl","equal_byte_comparisons.jsonl","pareto_front.csv",*[x+".jsonl" for x in DETAILS])

def read_catalog():
    c=json.loads(CATALOG.read_text())
    if c["schema"]!=1 or [x["id"] for x in c["settings"]]!=[f"S{i:02d}" for i in range(1,25)] or c["seeds"]!=[42,43,44] or c["budgets"]!=[1,2,3,4] or c["baselines"]!=["random"] or not c["full_baseline"] or c["thresholds"]!=[.05,.1,.2,.35] or c["matched_controls"]!=["matched_count","matched_bytes"]:
        raise ValueError("comprehensive campaign catalog contract")
    compact=c.get("compact",{})
    if compact.get("seed")!=42 or compact.get("screening")!="S14" or compact.get("anchors")!=["S01","S03","S04","S10","S13"] or compact.get("oldest_anchor") is not None or compact.get("training_runs")!=COMPACT_PRIMARY_COUNT or compact.get("counterfactual_all_subsets") is not True:
        raise ValueError("compact campaign catalog contract")
    for entry in c["settings"]:
        s=json.loads((ROOT/entry["path"]).read_text())
        if s["setting_id"]!=entry["id"] or s["setting"]!=entry["kind"]:raise ValueError("setting mismatch")
    return c

def variants(include_hybrids=False,comparison_axis=False):
    rows=read_core_signal_entries(include_hybrids,include_research=comparison_axis)
    if comparison_axis:
        from flcore.sync.comparison_registry import comparison_entries,native_operators,OPERATORS
        spec=json.loads((ROOT/"configs/sync/comparison_matrix.json").read_text())
        base=[{"id":r["id"].split("-")[0],"signal":r["signal"],"comparisons":["default",*native_operators(int(r["id"].split("-")[0][1:]))]} for r in rows if r["method"]=="M1"]
        if spec["signal_families"]!=base or spec["operators"]!=list(OPERATORS):raise ValueError("comparison matrix differs from typed registry")
        pairs=sum(len(x["comparisons"]) for x in base)
        from research_methodologies import variants as methodology_variants
        additional=len(methodology_variants())
        expected={"pairs":pairs,"primary_selectors":3*pairs,"methodology_screening_runs":additional,
                  "screening_runs":3*pairs+2+additional,
                  "hybrid_selectors":7*pairs,"exhaustive_training_runs":72*(140*pairs+5)}
        if any(spec.get(k)!=v for k,v in expected.items()):
            raise ValueError("comparison matrix count metadata differs from retained registry")
        rows=[*rows,*comparison_entries(rows)]
    selectors=[(x["id"],x["signal"],x["method"],x["policy"],x["flags"]) for x in rows]
    return [*selectors,("B-RANDOM","none","baseline","random",[])]

def _selector_parts(selector):
    if isinstance(selector,tuple):return selector
    if selector=="B-FULL":return (selector,"none","baseline","full",[])
    if selector=="B-RANDOM":return (selector,"none","baseline","random",[])
    from research_methodologies import resolve_selector
    row=resolve_selector(selector)
    if row is None:raise ValueError(f"cannot resolve legacy selector {selector}")
    return row["id"],row["signal"],row["method"],row["policy"],row["flags"]

def canonical_selector(selector):
    """Resolve either a legacy selector alias or canonical selector name."""
    return canonical_selector_name(*_selector_parts(selector))

def experiment_id(setting,seed,k,selector):
    selector,signal,mechanism,policy,flags=_selector_parts(selector)
    name=canonical_selector_name(selector,signal,mechanism,policy,flags)
    return f"{setting}__seed-{seed}__k-{k}__{name}"

def threshold_id(setting,seed,tau,selector):
    selector,signal,mechanism,policy,flags=_selector_parts(selector)
    name=canonical_selector_name(selector,signal,mechanism,policy,flags)
    return f"{setting}__seed-{seed}__threshold-{round(tau*100):02d}__{name}"

def primary_ids(comparison_axis=False,comparison_screen=False,comparison_shard=None):
    c=read_catalog()
    if comparison_screen:
        from research_methodologies import variants as methodology_variants
        return {experiment_id("S14",42,3,x) for x in [*variants(False,True),*methodology_variants()]}|{experiment_id("S14",42,5,"B-FULL")}
    settings,seeds=comparison_scope(c,comparison_shard)
    return {experiment_id(s["id"],seed,k,x) for s,seed,k,x in product(settings,seeds,c["budgets"],variants(True,comparison_axis))}|{experiment_id(s["id"],seed,5,"B-FULL") for s,seed in product(settings,seeds)}|{threshold_id(s["id"],seed,tau,x) for s,seed,tau,x in product(settings,seeds,c["thresholds"],variants(True,comparison_axis)[:-1])}

def expected_ids(comparison_axis=False,comparison_screen=False,comparison_shard=None):
    base=primary_ids(comparison_axis,comparison_screen,comparison_shard)
    if comparison_screen:return base
    sources={x for x in base if "__signal-" in x}
    return base|{x+"__selection-random__control-matched-bytes" for x in sources}|{x+"__selection-random__control-matched-count" for x in sources if "__threshold-" in x}

def comparison_scope(c,shard):
    if shard is None:return c["settings"],c["seeds"]
    sid,seed=shard
    settings=[s for s in c["settings"] if s["id"]==sid]
    if not settings or seed not in c["seeds"]:raise ValueError("invalid comparison shard")
    return settings,[seed]

def build(output,compact=False,require_shortlist=False,comparison_axis=False,comparison_screen=False,comparison_shard=None,shift_domain_screen=False):
    intervention_screen=shift_domain_screen=="interventions"
    budget_screen=shift_domain_screen=="budgets"
    alarm_screen=shift_domain_screen=="alarms"
    if shift_domain_screen:
        if intervention_screen:import intervention_campaign as panel
        elif budget_screen:import shift_budget_campaign as panel
        elif alarm_screen:import shift_alarm_campaign as panel
        else:import shift_domain_campaign as panel
    if shift_domain_screen and (compact or comparison_shard is not None or not comparison_screen or not comparison_axis):raise ValueError("domain screen requires separate comparison screen")
    if comparison_shard is not None and (compact or not comparison_axis or comparison_screen):raise ValueError("shards require comparison_exhaustive")
    if comparison_screen and not comparison_axis:raise ValueError("comparison screen requires comparison axis")
    from flcore.sync.backbone import BACKBONE
    from flcore.sync.bandwidth import ARTIFACTS as COMM_ARTIFACTS
    c=read_catalog();commit=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    generator=hashlib.sha256(b"".join((ROOT/p).read_bytes() for p in ("scripts/generate_streams.py","scripts/stream_design.py","scripts/validate_streams.py","scripts/build_ground_truth.py","system/flcore/sync/interventions.py"))).hexdigest()[:12]
    jobs=[]
    suite="shift_alarms" if alarm_screen else "shift_budgets" if budget_screen else "shift_interventions" if intervention_screen else "shift_domains" if shift_domain_screen else "comparisons" if comparison_screen else "comparison_exhaustive" if comparison_axis else "core" if compact else "exhaustive"
    seeds=[42] if comparison_screen else [c["compact"]["seed"]] if compact else c["seeds"]
    result_root=ROOT/"research_results"/((suite+"-" if comparison_axis else "compact-" if compact else "comprehensive-")+commit[:12])
    if comparison_shard is not None:result_root=result_root/(str(comparison_shard[0])+"-seed"+str(comparison_shard[1]))
    def add(stage,kind,ident,cfg,cmd,deps,artifacts):
        identity={k:v for k,v in cfg.items() if k not in ("data_root","source_output")}
        key=hashlib.sha256(json.dumps([kind,ident,commit,identity],sort_keys=True).encode()).hexdigest()[:16]
        jobs.append({"id":key,"semantic_id":ident,"stage":stage,"kind":kind,"config":cfg,"command":cmd,"dependencies":list(deps),"artifacts":[str(p) for p in artifacts],"source_commit":commit,"schema":2})
        return key
    data={}
    settings=c["settings"]+([{"id":"S14N10","name":"S14 paired split, ten clients","kind":"split_dynamic","path":"configs/sync/settings/S14N10.json"}] if compact else [])
    if shift_domain_screen:
        settings=panel.catalog();seeds=list(panel.SEEDS)
    elif comparison_screen:settings=[s for s in settings if s["id"]=="S14"]
    if comparison_shard is not None:settings,seeds=comparison_scope(c,comparison_shard)
    group_specs=[(next(s for s in settings if s["id"]==sid),seed) for sid,seed in panel.groups()] if alarm_screen else list(product(settings,seeds))
    for setting,seed in group_specs:
        sid=setting["id"];sp=ROOT/setting["path"];spec=json.loads(sp.read_text())
        spec_hash=hashlib.sha256(sp.read_bytes()).hexdigest()
        folder=ROOT/"research_data"/f"{sid}-seed{seed}-{generator}-{spec_hash[:12]}"
        cfg={"campaign":"controlled_comprehensive","setting_id":sid,"setting_name":setting["name"],"regime":spec["setting"],"partition_seed":seed,"clients":spec["clients"],"dataset":"cifar100","controlled_stream":True,"stream_spec_sha256":spec_hash,"data_root":str(folder)}
        ident=f"{sid}-seed{seed}"
        d=add("data","generate",ident+"-generate",cfg,[sys.executable,"scripts/generate_streams.py","--regime","clustered","--dataset","cifar100","--seed",str(seed),"--clients",str(spec["clients"]),"--output",str(folder),"--public-probe-per-class",str(PUBLIC_PROBE_PER_CLASS),"--controlled-stream",str(sp),"--download"],[],[folder/"manifest.json"])
        receipt=folder/"validation_receipt.json"
        v=add("data","validate",ident+"-validate",cfg,[sys.executable,"scripts/validate_streams.py",str(folder),"--receipt",str(receipt),"--verify-source"], [d],[receipt,*[folder/"ground_truth"/name for name in ("distributions.npz","specification.json","allocation_index.npz")]])
        data[sid,seed]=(folder,v,cfg,spec)
    training=[];sources=[]
    runtime=[*CORE_RUNTIME_FLAGS]+(["--sync-all-subsets"] if compact else [])
    shortlist_key=None;calibration_key=None;learning_rate=.005
    def add_case(sid,seed,mode,k,tau,selector,signal,mechanism,policy,options,stage=None,slot=None,calibration_lr=None):
            folder,dep,dcfg,spec=data[sid,seed]
            legacy_ident=f"{sid}-seed{seed}-k{k}-{selector}" if mode=="fixed" else f"{sid}-seed{seed}-t{round((slot if slot is not None else tau)*100):02d}-{selector}"
            selector_row=(selector,signal,mechanism,policy,options)
            ident=experiment_id(sid,seed,k,selector_row) if mode=="fixed" else threshold_id(sid,seed,slot if slot is not None else tau,selector_row)
            n=spec["clients"];memory=2500//n
            if calibration_lr is not None:
                legacy_ident+=f"-LR{calibration_lr:g}"
                ident+=f"__learning-rate-{calibration_lr:g}"
            active_runtime=[x for x in runtime if x!="--sync-all-subsets" or (n==5 and calibration_lr is None)]
            from research_outcome_analysis import all_subset_selectors
            if comparison_screen and n==5 and canonical_selector_name(*selector_row) in all_subset_selectors():active_runtime=[*active_runtime,"--sync-all-subsets"]
            forward_audit=comparison_screen and selector in ("B-FULL","B-RANDOM") and (not shift_domain_screen or intervention_screen and sid in ("IS24","IS25","IS26"))
            complementarity_audit=comparison_screen and selector=="B-RANDOM" and (not shift_domain_screen or intervention_screen and sid in ("IS00","IS09","IS10","IS18"))
            if forward_audit:active_runtime.append("--sync-forward-transfer-audit")
            if complementarity_audit:active_runtime.append("--sync-complementarity-audit")
            flags=[*options,*active_runtime]
            dimensions=selector_dimensions(selector,signal,mechanism,policy,options)
            canonical_selector=canonical_selector_name(selector,signal,mechanism,policy,options)
            cfg={**dcfg,"experiment_id":ident,"legacy_experiment_id":legacy_ident,"canonical_selector_name":canonical_selector,**dimensions,"selector_id":canonical_selector,"signal":signal,"mechanism":mechanism,"policy":policy,"k":k,"selection_mode":mode,"threshold":tau,"max_skip":4,
                 "backbone":BACKBONE,"memory":memory,"replay_batch":13,"training_seed":seed,"learning_rate":learning_rate if calibration_lr is None else calibration_lr,"evaluation_split":"validation",
                 "tasks":5,"rounds":50,"flags":flags,"selection_timing":"pretrain","public_probe_per_class":PUBLIC_PROBE_PER_CLASS,
                 "counterfactual_rounds":spec["counterfactual_rounds"]}
            if forward_audit:cfg["forward_transfer_audit"]=True
            if complementarity_audit:cfg["complementarity_audit"]=True
            if "~" in selector:cfg["comparison"]=selector.split("~",1)[1]
            for option,key in (("--sync-score-filter","score_filter"),("--sync-peer-objective","peer_objective"),("--sync-research-quantiles","research_quantiles"),("--sync-observation-size","observation_size"),("--sync-min-observation","min_observation"),("--sync-sketch-dim","sketch_dim"),("--sync-research-center","research_center"),("--sync-shift-reference","shift_reference"),("--sync-shift-peer","shift_peer"),("--sync-shift-acquisition","shift_acquisition"),("--sync-shift-fusion","shift_fusion"),("--sync-shift-multivariate","shift_multivariate"),("--sync-shift-vector","shift_vector"),("--sync-shift-projection","shift_projection"),("--sync-shift-fit-rounds","shift_fit_rounds"),("--sync-fusion-compare","fusion_compare"),("--sync-monitor-mode","monitor_mode"),("--sync-label-delay","label_delay"),("--sync-monitor-window","monitor_window"),("--sync-diagnostic-escalation","diagnostic_escalation"),("--sync-research-quantile-estimator","research_quantile_estimator")):
                if option in options:cfg[key]=options[options.index(option)+1]
            if compact:cfg.update(compact=True,all_subsets="--sync-all-subsets" in flags,threshold_slot=slot)
            elif comparison_screen and "--sync-all-subsets" in flags:cfg["all_subsets"]=True
            out=result_root/ident
            cmd=[sys.executable,"main.py","-data",str(folder),"-m","resnet18","-algo","FedAvg","-tasks","5","-nb","20","-nc",str(n),"-gr","49","-lbs","13","-lr",str(cfg["learning_rate"]),"-ls","5","-memory_size",str(memory),"-memory_batch_size","13","-seed",str(seed),"--sync-er","--sync-memory-profile","uniform","--sync-aggregation","complete","--sync-weighting","current","--sync-local-capture","--sync-policy",policy,"--sync-k",str(k),"--sync-mode",mode,"--sync-threshold",str(tau),"--sync-max-skip","4","--sync-output",str(out),"--sync-checkpoint","--sync-eval-split","validation",*flags]
            if calibration_lr is not None:
                cfg.update(prefix_rounds=20)
                return add("calibration","calibration",ident,cfg,cmd+["--sync-stop-after-round","19"],[dep],[out/name for name in ("status.json","config.json","server_metrics.jsonl","rounds.jsonl","communication_events.jsonl","provenance.json")])
            artifacts=[out/name for name in ("final_summary.json","status.json","communication_events.jsonl","server_metrics.jsonl","server.pt","provenance.json","rounds.jsonl","config.json","decisions.jsonl","report_arrivals.jsonl","counterfactuals.jsonl","analysis/ground_truth_comparison.json",*COMM_ARTIFACTS,"heldout_test_metrics.json",*[f"ground_truth/{name}" for name in ("dataset_manifest.json","validation_receipt.json","distributions.npz","specification.json","allocation_index.npz")])]
            if mechanism!="baseline":artifacts += [out/"matched_byte_plan.json",out/"matched_byte_count_schedule.json"]
            key=add(stage or ("baselines" if mechanism=="baseline" else "signals"),"train",ident,cfg,cmd,[dep]+([calibration_key] if compact else [])+([shortlist_key] if compact and stage!="screening" else []),artifacts)
            training.append(key)
            if mechanism!="baseline":sources.append((key,ident,cfg,out,cmd,artifacts,dep))
    finalists=None
    calibration_ready=True
    if compact:
        from compact_calibration import calibration_valid
        calibration_jobs=[]
        for lr in (.005,.01,.02):
            key=add_case("S14",42,"fixed",5,.1,"B-FULL","none","baseline","full",[],calibration_lr=lr)
            calibration_jobs.append(jobs[-1])
        cal_receipt=result_root/"calibration.json"
        calibration_key=add("calibration","analysis","compact-calibration",{"scope":"compact_calibration","candidates":calibration_jobs},[sys.executable,"scripts/compact_calibration.py","--ledger",str(output.resolve()),"--output",str(cal_receipt)],[j["id"] for j in calibration_jobs],[cal_receipt])
        calibration_ready=calibration_valid(jobs[-1])
        if calibration_ready:learning_rate=json.loads(cal_receipt.read_text())["learning_rate"]
    if compact and calibration_ready:
        from compact_campaign import compact_cases,shortlist_valid,scale_cases
        for sid,mode,k,tau,x in compact_cases(None):
            add_case(sid,42,mode,k,tau,*x,stage="screening")
        screen=[j for j in jobs if j["kind"]=="train"]
        receipt=result_root/"shortlist.json"
        shortlist_key=add("shortlist","analysis","compact-shortlist",{"scope":"compact_shortlist","catalog_sha256":hashlib.sha256(CATALOG.read_bytes()).hexdigest(),"screening_jobs":screen},[sys.executable,"scripts/compact_campaign.py","--ledger",str(output.resolve()),"--output",str(receipt)],training.copy(),[receipt])
        if shortlist_valid(jobs[-1]):
            selection=json.loads(receipt.read_text());finalists=selection["finalists"]
            for sid,mode,k,tau,x in [*compact_cases(finalists)[SCREEN_COUNT:],*scale_cases(finalists)]:
                actual=selection["thresholds"][x[0]][str(tau)] if mode=="threshold" else tau
                add_case(sid,42,mode,k,actual,*x,stage="scale" if sid=="S14N10" else "adaptive" if mode=="threshold" else "participation" if sid=="S14" else "generalization",slot=tau if mode=="threshold" else None)
        elif require_shortlist:
            raise ValueError("complete and verify the screening jobs before expanding the compact ledger")
    elif alarm_screen:
        for setting,seed in group_specs:
            for x in panel.cases():add_case(setting["id"],seed,"fixed",3,.1,*x)
    elif shift_domain_screen:
        for setting,seed in group_specs:
            if budget_screen:
                for tau,x in product(panel.THRESHOLDS,panel.cases()):add_case(setting["id"],seed,"threshold",5,tau,*x)
                add_case(setting["id"],seed,"fixed",3,.1,"B-RANDOM","none","baseline","random",[])
            else:
                for x in (panel.cases(setting["id"]) if intervention_screen else panel.cases()):add_case(setting["id"],seed,"fixed",3,.1,*x)
            add_case(setting["id"],seed,"fixed",5,.1,"B-FULL","none","baseline","full",[])
    elif comparison_screen:
        from research_methodologies import variants as methodology_variants
        for x in [*variants(False,True),*methodology_variants()]:add_case("S14",42,"fixed",3,.1,*x)
        add_case("S14",42,"fixed",5,.1,"B-FULL","none","baseline","full",[])
    elif not compact:
        for setting,seed in product(settings,seeds):
            cases=[("fixed",k,.1,*x) for k,x in product(c["budgets"],variants(True,comparison_axis))]+[("fixed",5,.1,"B-FULL","none","baseline","full",[])]+[("threshold",5,tau,*x) for tau,x in product(c["thresholds"],variants(True,comparison_axis)[:-1])]
            for case in cases:add_case(setting["id"],seed,*case)
    for key,source_id,source_cfg,source_out,source_cmd,source_artifacts,dep in sources:
        if (comparison_screen and not budget_screen) or (compact and source_cfg["selection_mode"]!="threshold"):continue
        modes=["matched_bytes"]+(["matched_count"] if source_cfg["selection_mode"]=="threshold" else [])
        for mode in modes:
            suffix="B-BYTES" if mode=="matched_bytes" else "B-COUNT"
            ident=source_id+("__selection-random__control-matched-bytes" if mode=="matched_bytes" else "__selection-random__control-matched-count");out=source_out.with_name(ident)
            active_runtime=[x for x in runtime if x!="--sync-all-subsets" or source_cfg.get("all_subsets")]
            baseline_selector=suffix+"-"+source_cfg.get("legacy_selector_id",source_cfg["selector_id"])
            dimensions=selector_dimensions(baseline_selector,"none","baseline","random",[])
            canonical_selector=canonical_selector_name(baseline_selector,"none","baseline","random",[])
            cfg={**source_cfg,"experiment_id":ident,"legacy_experiment_id":source_id+"-"+suffix,"canonical_selector_name":canonical_selector,**dimensions,"selector_id":canonical_selector,"signal":"none","mechanism":"baseline","policy":"random","selection_mode":mode,"source_selection_mode":source_cfg["selection_mode"],"source_experiment_id":source_id,"source_selector_id":source_cfg.get("legacy_selector_id",source_cfg["selector_id"]),"source_canonical_selector_id":source_cfg["selector_id"],"source_output":str(source_out),"comparison":None,"flags":list(active_runtime)}
            cmd=source_cmd[:source_cmd.index("--sync-eval-split")+2]+list(active_runtime)
            for flag,value in (("--sync-policy","random"),("--sync-mode","fixed"),("--sync-output",str(out))):cmd[cmd.index(flag)+1]=value
            cmd += ["--sync-count-schedule",str(source_out/("participation_schedule.json" if mode=="matched_count" else "matched_byte_count_schedule.json"))]
            artifacts=[out/p.relative_to(source_out) for p in source_artifacts if p.name not in ("matched_byte_plan.json","matched_byte_count_schedule.json")]
            training.append(add("matched" if compact else "baselines","train",ident,cfg,cmd,[dep,key],artifacts))
    result=result_root/"analysis"
    validation_key=None
    shift_validation_key=None
    if comparison_screen:
        validation_key=add("research-validation","analysis","research-synthetic-validation",{"scope":"research_synthetic_validation","seed":90210},[sys.executable,"scripts/research_validation.py","--seed","90210","--output",str(result/"research_synthetic_validation.json")],[],[result/"research_synthetic_validation.json"])
    if comparison_screen:
        shift_validation_key=add("shift-validation","analysis","shift-synthetic-benchmark",{"scope":"shift_synthetic_benchmark","seed":19031},[sys.executable,"scripts/shift_benchmark.py","--seed","19031","--output",str(result/"shift_synthetic_benchmark.json")],[],[result/"shift_synthetic_benchmark.json"])
    final_validation_key=None
    if comparison_screen and not shift_domain_screen:
        final_validation_key=add("final-validation","analysis","final-research-validation",{"scope":"final_research_validation","seed":71423},[sys.executable,"scripts/final_research_analysis.py","--seed","71423","--output",str(result/"final_research_validation.json")],[],[result/"final_research_validation.json"])
    reparameterization_key=None
    if comparison_screen and not shift_domain_screen:
        control=next(j for j in jobs if j["kind"]=="train" and j["config"]["selector_id"]=="B-FULL")
        checkpoint=next(p for p in control["artifacts"] if Path(p).name=="server.pt")
        data_root=control["config"]["data_root"]
        reparameterization_key=add("reparameterization-validation","analysis","reparameterization-control",{"scope":"reparameterization_control","checkpoint":checkpoint,"data_root":data_root},[sys.executable,"scripts/reparameterization_control.py","--checkpoint",checkpoint,"--data",data_root,"--output",str(result/"reparameterization_control.json")],[control["id"]],[result/"reparameterization_control.json"])
    if compact and require_shortlist and not calibration_ready:raise ValueError("complete learning-rate calibration first")
    if not compact or finalists is not None:
        if compact:
            from compact_campaign import compact_ids,EXTRA_OUTPUTS
            expected=compact_ids(finalists,include_scale=True)
            deps=[*training,shortlist_key,calibration_key,*[v for _,v,_,_ in data.values()]]
            cfg={"scope":"controlled_compact","expected_training":COMPACT_TRAIN_COUNT,"expected_ids":sorted(expected),"expected_groups":7,"calibration":str(cal_receipt),"catalog_sha256":hashlib.sha256(CATALOG.read_bytes()).hexdigest(),"shortlist":str(receipt)}
            outputs=(*OUTPUTS,*EXTRA_OUTPUTS)
        elif alarm_screen:
            expected=panel.ids();deps=[*training,validation_key,shift_validation_key]
            outputs=("alarm_panel.json",)
            cfg={"scope":"shift_alarm_analysis","expected_training":len(expected),"expected_ids":sorted(expected)}
        elif shift_domain_screen:
            expected=panel.ids();deps=[*training,validation_key,shift_validation_key]
            outputs=("domain_matrix.csv","domain_matrix.json","domain_baseline_deltas.csv","domain_seed_summary.csv")+(("intervention_harm.jsonl","advanced_intervention_analysis.json") if intervention_screen else ())
            cfg={"scope":"shift_budget_analysis" if budget_screen else "shift_intervention_analysis" if intervention_screen else "shift_domain_analysis","expected_training":len(expected),"expected_ids":sorted(expected)}
        else:
            expected=expected_ids(comparison_axis,comparison_screen,comparison_shard);deps=[*training,validation_key,shift_validation_key] if comparison_screen else training;outputs=(*OUTPUTS,"research_decision_diagnostics.jsonl","research_rate_distortion.jsonl","research_outcomes.jsonl","research_coalition_attribution.jsonl","research_panel_eligibility.json") if comparison_screen else OUTPUTS
            cfg={"scope":"controlled_comprehensive","expected_training":len(expected),"comparison_axis":comparison_axis,"comparison_screen":comparison_screen,"comparison_shard":comparison_shard,"catalog_sha256":hashlib.sha256(CATALOG.read_bytes()).hexdigest()}
        if reparameterization_key is not None:deps.append(reparameterization_key)
        if final_validation_key is not None:deps.append(final_validation_key)
        add("postprocess","analysis","compact-analysis" if compact else "comprehensive-analysis",cfg,[sys.executable,"scripts/shift_alarm_campaign.py" if alarm_screen else "scripts/shift_budget_campaign.py" if budget_screen else "scripts/intervention_campaign.py" if intervention_screen else "scripts/shift_domain_campaign.py" if shift_domain_screen else "scripts/analyze_controlled_campaign.py","--ledger",str(output.resolve()),"--output",str(result)],deps,[result/name for name in outputs])
        assert len(training)==len(expected)==(COMPACT_TRAIN_COUNT if compact else len(expected)) and {j["semantic_id"] for j in jobs if j["kind"]=="train"}==expected
    assert len(jobs)==((COMPACT_JOB_COUNT if finalists is not None else (SCREEN_COUNT+55) if calibration_ready else 54) if compact else (len(expected)+2*len(data)+1+2*int(comparison_screen)+int(reparameterization_key is not None)+int(final_validation_key is not None)))
    assert len({j["id"] for j in jobs})==len(jobs)
    from run_campaign import dependency_order
    dependency_order(jobs)
    output.parent.mkdir(parents=True,exist_ok=True);tmp=output.with_suffix(".tmp")
    tmp.write_text("".join(json.dumps(j,sort_keys=True)+"\n" for j in jobs));tmp.replace(output)
    print(json.dumps({"suite":suite,"planned_training_jobs":COMPACT_TRAIN_COUNT if compact else len(expected),"planned_jobs":COMPACT_JOB_COUNT if compact else (len(expected)+2*len(data)+1+2*int(comparison_screen)+int(reparameterization_key is not None)+int(final_validation_key is not None)),"calibration_prefixes":3 if compact else 0,"expanded":not compact or finalists is not None,"settings":len(settings),"seeds":seeds,"budgets":c["budgets"],"jobs":len(jobs),"training_jobs":len(training),"baseline_runs":sum(j["kind"]=="train" and j["config"]["mechanism"]=="baseline" for j in jobs)},indent=2))
    return jobs
