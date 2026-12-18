#!/usr/bin/env python3
"""Canonical staged campaign ledger. Conditional extensions are not fake jobs."""
import argparse
import hashlib
import json
from pathlib import Path
import shlex
import sys
import itertools
import subprocess
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"system"))
from flcore.sync.backbone import BACKBONE
from core_suite import read_core_signal_entries,CORE_SIGNAL_COUNT,PUBLIC_PROBE_PER_CLASS,CORE_REGIME,CORE_RUNTIME_FLAGS
from selector_naming import canonical_selector_name,selector_dimensions
ROOT=Path(__file__).resolve().parents[1]

def build(output,tiny_root=None,suite="core",require_shortlist=False,comparison_shard=None):
    if comparison_shard is not None and suite!="comparison_exhaustive":raise ValueError("comparison shard requires comparison_exhaustive")
    if suite=="utility":
        if tiny_root is not None:raise ValueError("utility uses controlled CIFAR-100")
        from utility_campaign import build as utility_build
        return utility_build(output)
    if suite in ("shift_domains","shift_interventions","shift_budgets","shift_alarms"):
        if tiny_root is not None:raise ValueError("domain screen uses CIFAR-100")
        from campaign_matrix import build as comprehensive
        return comprehensive(output,comparison_axis=True,comparison_screen=True,shift_domain_screen="alarms" if suite=="shift_alarms" else "budgets" if suite=="shift_budgets" else "interventions" if suite=="shift_interventions" else True)
    if suite in ("core","exhaustive","comparisons","comparison_exhaustive"):
        if tiny_root is not None:raise ValueError("TinyImageNet only belongs to extended suite")
        from campaign_matrix import build as comprehensive
        return comprehensive(output,compact=suite=="core",require_shortlist=require_shortlist,comparison_axis=suite in ("comparisons","comparison_exhaustive"),comparison_screen=suite=="comparisons",comparison_shard=comparison_shard)
    if suite=="pilot":suite="core"
    if suite not in ("core","extended"):raise ValueError("unknown suite")
    if tiny_root is not None and suite!="extended":raise ValueError("TinyImageNet is an explicit extended-suite experiment")
    jobs=[]; seen=set()
    commit=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    generator_digest=hashlib.sha256((ROOT/"scripts/generate_streams.py").read_bytes()).hexdigest()[:12]
    stream_spec=ROOT/"configs/sync/controlled_stream.json"
    if suite=="core":
        generator_digest=hashlib.sha256(b"".join((ROOT/name).read_bytes() for name in ("scripts/generate_streams.py","scripts/stream_design.py","scripts/build_ground_truth.py","scripts/validate_streams.py","configs/sync/controlled_stream.json"))).hexdigest()[:12]
    def add(stage,kind,config,command,deps=(),artifacts=()):
        key=hashlib.sha256(json.dumps([kind,config,commit],sort_keys=True).encode()).hexdigest()[:16]
        if key in seen:
            return key
        seen.add(key)
        jobs.append({"id":key,"stage":stage,"kind":kind,"config":config,"command":command,"source_commit":commit,"schema":2,
                     "dependencies":list(deps),"artifacts":list(artifacts)})
        return key
    data={}
    dimensions={}
    def register(tag,regime,seed,n=5,dataset="cifar100",gen_flags=(),stage="data_extended"):
        tasks,classes=(10,20) if dataset=="tinyimagenet" else (5,2) if dataset=="cifar10" else (5,20)
        folder=ROOT/"research_data"/f"{tag}-{seed}-n{n}-{generator_digest}"
        cfg={"regime":regime,"tag":tag,"partition_seed":seed,"clients":n,"dataset":dataset,"generation_flags":list(gen_flags)}
        command=[sys.executable,"scripts/generate_streams.py","--regime",regime,"--dataset",dataset,"--seed",str(seed),"--clients",str(n),"--output",str(folder),*gen_flags]
        if dataset!="tinyimagenet":command.append("--download")
        if tag==CORE_REGIME:cfg.update(controlled_stream=True,stream_spec_sha256=hashlib.sha256(stream_spec.read_bytes()).hexdigest())
        d=add(stage,"generate",cfg,command,artifacts=[str(folder/"manifest.json")])
        receipt=folder/"validation_receipt.json"
        v=add(stage,"validate",cfg,[sys.executable,"scripts/validate_streams.py",str(folder),"--receipt",str(receipt)]+(["--verify-source"] if tag==CORE_REGIME else []),deps=[d],artifacts=[str(receipt)]+([str(folder/"ground_truth"/name) for name in ("distributions.npz","specification.json","allocation_index.npz")] if tag==CORE_REGIME else []))
        data[tag,seed,n]=(folder,v);dimensions[tag,seed,n]=(dataset,tasks,classes)
    if suite=="core":
        register(CORE_REGIME,"clustered",42,gen_flags=("--public-probe-per-class",str(PUBLIC_PROBE_PER_CLASS),"--controlled-stream",str(stream_spec)),stage="data")
    else:
        for n in (5,10,20,50):
            regimes_for_n=("near","separated","changing","clustered","dirichlet","conditional","drift") if n==5 else ("near","clustered","separated")
            for regime,seed in itertools.product(regimes_for_n,(42,43,44)):
                folder=ROOT/"research_data"/f"{regime}-{seed}-n{n}-{generator_digest}"
                config={"regime":regime,"partition_seed":seed,"clients":n}
                stage=("pilot" if regime in ("near","separated","changing") else "ablation") if n==5 else "scale"
                d=add(stage,"generate",config,[sys.executable,"scripts/generate_streams.py","--regime",regime,
                     "--seed",str(seed),"--clients",str(n),"--output",str(folder),"--download"],
                     artifacts=[str(folder/"manifest.json")])
                receipt=folder/"validation_receipt.json"
                v=add(stage,"validate",config,[sys.executable,"scripts/validate_streams.py",str(folder),"--receipt",str(receipt)],deps=[d],artifacts=[str(receipt)])
                data[regime,seed,n]=(folder,v)
    def run(stage,policy,regime,seed,k=3,flags=(),n=5,extra_deps=(),eval_split=None,training_seed=None,entry=None):
        folder,dep=data[regime,seed,n]
        split=eval_split or ("test" if seed in (45,46,47) else "validation")
        training_seed=seed if training_seed is None else training_seed
        dataset,tasks,classes=dimensions.get((regime,seed,n),("cifar100",5,20))
        total_rounds=tasks*10
        cfg={"backbone":BACKBONE,"memory":500,"replay_batch":13,"policy":policy,"regime":regime,"partition_seed":seed,"training_seed":training_seed,"evaluation_split":split,"dataset":dataset,"tasks":tasks,"rounds":total_rounds,
             "k":n if policy=="full" else k,"flags":list(flags),"clients":n}
        if entry is not None:
            dimensions=selector_dimensions(entry["id"],entry["signal"],entry["method"],entry["policy"],entry["flags"])
            canonical=canonical_selector_name(entry["id"],entry["signal"],entry["method"],entry["policy"],entry["flags"])
            legacy_experiment=f"{regime}-seed{training_seed}-clients-{n}-k-{cfg['k']}-{entry['id']}"
            semantic_experiment=f"setting-{regime}__seed-{training_seed}__clients-{n}__k-{cfg['k']}__{canonical}"
            cfg.update(signal=entry["signal"],mechanism=entry["method"],experiment_id=semantic_experiment,legacy_experiment_id=legacy_experiment,selector_id=canonical,legacy_selector_id=entry["id"],canonical_selector_name=canonical,**dimensions,selection_timing="pretrain",public_probe_per_class=PUBLIC_PROBE_PER_CLASS,controlled_stream=True,stream_spec_sha256=hashlib.sha256(stream_spec.read_bytes()).hexdigest(),data_root=str(folder),counterfactual_rounds=json.loads(stream_spec.read_text())["counterfactual_rounds"])
        key=hashlib.sha256(json.dumps([cfg,commit],sort_keys=True).encode()).hexdigest()[:16]
        out=ROOT/"research_results"/key
        command=[sys.executable,"main.py","-data",str(folder),"-m","resnet18","-algo","FedAvg",
                 "-tasks",str(tasks),"-nb",str(classes),"-nc",str(n),"-gr",str(total_rounds-1),"-lbs","13","-lr","0.005","-ls","5",
                 "-memory_size","500","-memory_batch_size","13","-seed",str(training_seed),
                 "--sync-er","--sync-memory-profile","uniform","--sync-aggregation","complete","--sync-weighting","current","--sync-local-capture","--sync-policy",policy,"--sync-k",str(cfg["k"]),"--sync-output",str(out),"--sync-checkpoint","--sync-eval-split",split,*flags]
        return add(stage,"train",cfg,command,[dep,*extra_deps],[str(out/"final_summary.json"),str(out/"status.json"),
            str(out/"communication_events.jsonl"),str(out/"server_metrics.jsonl"),str(out/"server.pt"),str(out/"provenance.json"),str(out/"rounds.jsonl")]+([str(out/"config.json"),str(out/"decisions.jsonl"),str(out/"report_arrivals.jsonl"),str(out/"analysis"/"ground_truth_comparison.json"),*[str(out/name) for name in ("model_wire_schema.json","communication_summary.json","communication_rounds.jsonl","communication_clients.jsonl","participation_schedule.json","heldout_test_metrics.json","matched_byte_plan.json","matched_byte_count_schedule.json")],*[str(out/"ground_truth"/name) for name in ("dataset_manifest.json","validation_receipt.json","distributions.npz","specification.json","allocation_index.npz")]] if entry is not None else [])+([str(out/"counterfactuals.jsonl")] if "--sync-counterfactual" in flags else []))
    if suite=="core":
        for entry in read_core_signal_entries():
            run("signals",entry["policy"],entry["regime"],entry["seed"],entry["k"],flags=[*entry["flags"],*CORE_RUNTIME_FLAGS],entry=entry)
        training=[j["id"] for j in jobs if j["kind"]=="train"]
        if len(training)!=CORE_SIGNAL_COUNT:raise ValueError("core must contain the configured training jobs")
        results=ROOT/"research_results"/("signal-matrix-"+commit[:12])
        add("postprocess","analysis",{"scope":"signal_matrix"},
            [sys.executable,"scripts/analyze_signal_matrix.py","--ledger",str(output.resolve()),"--output",str(results)],
            training,[str(results/"matrix.csv"),str(results/"matrix.json"),str(results/"regime_metrics.csv"),str(results/"round_metrics.csv"),str(results/"signal_comparisons.csv"),str(results/"counterfactual_metrics.csv"),str(results/"ground_truth_heatmap.png"),str(results/"coverage_by_regime.png"),str(results/"transition_response.csv"),str(results/"optimization_comparisons.csv"),str(results/"omission_comparisons.csv"),str(results/"participation_heatmap.png"),str(results/"learning_curves.png"),str(results/"communication_tradeoff.png"),str(results/"signal_validity.png")])
    else:
        policies=("full","random","oldest","own","server","peer")
        regimes=("near","separated","changing")
        for policy,regime,seed in itertools.product(policies,regimes,(42,43,44)):
            run("pilot",policy,regime,seed)
        for policy,regime,seed in itertools.product(policies,("clustered","dirichlet","conditional","drift"),(42,43,44)):
            run("ablation",policy,regime,seed,flags=("--sync-windowed",) if regime=="drift" else ())
        for policy,regime,seed,k in itertools.product(policies[1:],regimes,(42,43,44),(2,4,5)):
            run("budget",policy,regime,seed,k)
        for policy,regime,seed,tau in itertools.product(("own","server","peer"),regimes,(42,43,44),(.05,.1,.2,.35)):
            run("threshold",policy,regime,seed,flags=("--sync-mode","threshold","--sync-threshold",str(tau)))
        variants={
          "own":[("--sync-local-reference",x) for x in ("previous","window")],
          "server":[("--sync-bank-reference",x) for x in ("prior","mean","weighted_mean","envelope","history")]+
                   [("--sync-delivery",x) for x in ("broadcast","telemetry")]+[("--sync-include-self",),("--sync-bank-transfer","delta")],
          "peer":[("--sync-peer-solver","greedy"),("--sync-peer-objective","coverage")]}
        for policy,opts in variants.items():
            for flags,regime,seed in itertools.product(opts,regimes,(42,43,44)):
                run("ablation",policy,regime,seed,flags=flags)
        for policy,regime,seed in itertools.product(policies,regimes,(42,43,44)):
            for flags in (("--sync-refresh",),("--sync-posttrain",),
                          ("--sync-max-skip","2"),("--sync-max-skip","8")):
                run("mechanism",policy,regime,seed,flags=flags)
        for policy,regime,seed in itertools.product(policies,regimes,(42,43,44)):
            run("counterfactual",policy,regime,seed,flags=("--sync-counterfactual",))
        for policy,regime,seed,signal in itertools.product(("own","server","peer"),regimes,(42,43,44),("replay","feature","gradient","update")):
            flags=("--sync-signal",signal)
            if signal=="update":flags+=("--sync-posttrain","--sync-native-space")
            if signal=="gradient":flags+=("--sync-native-space",)
            run("signals",policy,regime,seed,flags=flags)
        for policy,regime,seed in itertools.product(("cached","update_match","combined12","combined13","combined23","combined123"),regimes,(42,43,44)):
            flags=("--sync-signal","update","--sync-native-space") if policy=="update_match" else ()
            run("advanced",policy,regime,seed,flags=flags)
        for policy,regime,seed in itertools.product(("combined12","combined123"),regimes,(42,43,44)):
            run("advanced",policy,regime,seed,flags=("--sync-combine-rule","intersection"))
        impact_jobs=[]
        for regime,seed in itertools.product(regimes,(42,43,44)):
            impact_jobs.append(run("impact_data","cached",regime,seed,flags=("--sync-counterfactual","--sync-all-subsets")))
        model=ROOT/"research_results"/("impact_model-"+commit[:12]+".json")
        fit=add("impact_fit","fit",{"fit_seeds":[42],"cal_seeds":[43,44],"coverage":.5},[sys.executable,"scripts/fit_impact.py","--ledger",str(output.resolve()),"--output",str(model),"--fit-seeds","42","--cal-seeds","43","44","--coverage",".5"],impact_jobs,[str(model)])
        for regime,seed in itertools.product(regimes,(45,46,47)):
            folder=ROOT/"research_data"/f"{regime}-{seed}-n5-{generator_digest}"
            cfg={"regime":regime,"partition_seed":seed,"clients":5}
            d=add("adaptive", "generate",cfg,[sys.executable,"scripts/generate_streams.py","--regime",regime,"--seed",str(seed),"--clients","5","--output",str(folder),"--download"],artifacts=[str(folder/"manifest.json")])
            receipt=folder/"validation_receipt.json"
            v=add("adaptive","validate",cfg,[sys.executable,"scripts/validate_streams.py",str(folder),"--receipt",str(receipt)],deps=[d],artifacts=[str(receipt)]);data[regime,seed,5]=(folder,v)
            for policy in ("full","random","oldest","cached","peer"):
                run("adaptive",policy,regime,seed)
            for extra in ((),("--sync-soft-budget",)):
                run("adaptive","adaptive",regime,seed,flags=("--sync-impact-model",str(model),*extra),extra_deps=[fit])
        for n,policy,regime,seed in itertools.product((10,20,50),("full","random","oldest","cached","peer"),("near","clustered","separated"),(42,43,44)):
            run("scale",policy,regime,seed,k=max(1,int(.6*n)),n=n,flags=("--sync-peer-solver","greedy") if policy in ("cached","peer") else ())
        extended=("replay_histogram","prototypes","feature_covariance","spectral","parameter_norms",
                  "normalization","predictions","loss","uncertainty","entropy","jacobian","fisher","gradient_variance")
        for policy,regime,seed,signal in itertools.product(("own","server","peer"),regimes,(42,43,44),extended):
            run("extended_signals",policy,regime,seed,flags=("--sync-signal",signal,"--sync-native-space"))
        for policy,regime,seed,metric in itertools.product(("own","server","peer"),regimes,(42,43,44),("js","hellinger")):
            run("extended_signals",policy,regime,seed,flags=("--sync-histogram-distance",metric))
        # Derive count schedules after actual threshold/adaptive runs. This is an
        # offline matched-rate baseline, not a deployable predictive scheduler.
        sources=[j for j in jobs if j["kind"]=="train" and j["stage"] in ("threshold","adaptive")
                 and j["config"]["policy"] in ("own","server","peer","adaptive")]
        for job in sources:
            cfg=job["config"];out=Path(job["artifacts"][0]).parent
            schedule=ROOT/"research_results"/"count_schedules"/(job["id"]+".json")
            dep=add("rate_matched","schedule",{"source":job["id"]},[sys.executable,"scripts/extract_count_schedule.py",str(out/"rounds.jsonl"),"--output",str(schedule)],[job["id"]],[str(schedule)])
            run("rate_matched","random",cfg["regime"],cfg["partition_seed"],flags=("--sync-count-schedule",str(schedule)),extra_deps=[dep])
        for job in [j for j in jobs if j["kind"]=="train" and j["stage"] in ("counterfactual","impact_data")]:
            out=Path(job["artifacts"][0]).parent
            result=out/"counterfactual_analysis.json"
            add("counterfactual_analysis","analysis",{"source":job["id"]},[sys.executable,"scripts/analyze_counterfactuals.py",str(out/"counterfactuals.jsonl"),"--output",str(result)],[job["id"]],[str(result)])
        for regime,seed in itertools.product(regimes,(42,43,44)):
            for flags in (("--sync-peer-loss",".1"),("--sync-peer-loss",".3")):
                run("network","peer",regime,seed,flags=flags)
        for regime,seed in itertools.product(regimes,(42,43,44)):
            for horizon in (3,12):
                run("continuation","cached",regime,seed,flags=("--sync-counterfactual","--sync-counterfactual-horizon",str(horizon),"--sync-verify-branches"))
        failures=ROOT/"configs/sync/robustness_failures.json"
        for policy,regime,seed in itertools.product(("full","random","own","server","peer"),regimes,(42,43,44)):
            flags=("--sync-failures",str(failures))
            if policy=="peer":flags+=("--sync-peer-transport","central")
            run("robustness",policy,regime,seed,flags=flags)
            if policy=="peer":
                run("robustness",policy,regime,seed,flags=flags+("--sync-fallback",))
        from flcore.sync.expanded_registry import KINDS,NATIVE
        for entry,regime,seed in itertools.product(
                [e for e in read_core_signal_entries(True) if e["flags"][1] in KINDS],regimes,(42,43,44)):
            run("expanded_statistics",entry["policy"],regime,seed,flags=entry["flags"])
        for objective,regime,seed in itertools.product(("gradient_match","gradient_cancellation_match"),regimes,(42,43,44)):
            run("coalition_gradient_ablation","peer",regime,seed,flags=("--sync-signal","tier_a_gradients","--sync-native-space","--sync-peer-objective",objective))
        # Focused implementation-extension matrices; no automatic training invocation.
        new_signals=("multichannel","gradient_conflict","information","temporal","bayesian_head",
                     "representation_anchor","replay_diagnostics","fisher_full","parameter_jacobian","head_hessian","conditional_moments")
        for policy,regime,seed,signal in itertools.product(("own","server","peer"),regimes,(42,43,44),new_signals):
            run("math_signals",policy,regime,seed,flags=("--sync-signal",signal,"--sync-native-space"))
        for regime,seed in itertools.product(regimes,(42,43,44)):
            for policy in ("cached","peer"):
                for weight in ("samples","replay","aggregation"):
                    run("weighted",policy,regime,seed,flags=("--sync-coverage-weight",weight))
                run("weighted",policy,regime,seed,flags=("--sync-signal","multichannel","--sync-native-space","--sync-coverage-weight","replay"))
            run("weighted","update_match",regime,seed,flags=("--sync-signal","update","--sync-native-space","--sync-update-weighted"))
            run("weighted","cached",regime,seed,flags=("--sync-staleness-predict",))
            for policy in ("combined13","combined23","combined123"):
                run("weighted",policy,regime,seed,flags=("--sync-joint-hybrid",))
            for policy in ("own","server","combined12"):
                run("dynamic_threshold",policy,regime,seed,flags=("--sync-mode","threshold","--sync-dynamic-threshold"))
            for policy,tau in itertools.product(("combined12","combined13","combined23","combined123"),(.05,.1,.2,.35)):
                run("combined_threshold",policy,regime,seed,flags=("--sync-mode","threshold","--sync-threshold",str(tau)))
            for policy in ("random","own","server","peer","cached"):
                for cap in (190000000,280000000,370000000):
                    run("hard_bytes",policy,regime,seed,k=5,flags=("--sync-byte-cap",str(cap),"--sync-bootstrap-byte-cap","500000000"))
                run("hard_bytes",policy,regime,seed,k=3,flags=("--sync-campaign-byte-cap","14000000000","--sync-budget-reserve"))
            for policy in ("own","server","peer"):
                for fmt in ("json","fp16","int8"):
                    run("encoding",policy,regime,seed,flags=("--sync-signal","feature","--sync-wire-format",fmt))
                for epsilon in (.5,2.):
                    run("privacy",policy,regime,seed,flags=("--sync-histogram-rr-epsilon",str(epsilon)))
                run("encoding",policy,regime,seed,flags=("--sync-charge-control",))
            # Retired peer gossip/topology jobs remain only in historical ledgers.
            for length in (2,4):
                run("comparators","block_random",regime,seed,flags=("--sync-block-length",str(length)))
            run("comparators","divfl_sketch",regime,seed,flags=("--sync-signal","gradient","--sync-native-space"))
            for policy in ("oldest","random"):
                run("continuation_extended","cached",regime,seed,flags=("--sync-counterfactual","--sync-counterfactual-horizon","12","--sync-continuation-policy",policy,"--sync-oracle-past-weight","1"))
        # Controlled unequal workloads, asynchronous/recurring drift and conditional domains.
        for seed in (42,43,44):
            for tag,regime,gflags in (("unequal","separated",("--workload-skew","1.5")),
                     ("abrupt","drift",("--drift-pattern","abrupt")),("recurring","drift",("--drift-pattern","recurring")),
                     ("asynchronous","drift",("--drift-pattern","asynchronous")),
                     ("color","conditional",("--conditional-domain","color")),("contrast","conditional",("--conditional-domain","contrast"))):
                register(tag,regime,seed,gen_flags=gflags)
                for policy in policies:
                    run("data_extended",policy,tag,seed,flags=("--sync-windowed",) if regime=="drift" else ())
            register("cifar10_near","near",seed,dataset="cifar10",stage="dataset_transfer")
            for policy in policies:run("dataset_transfer",policy,"cifar10_near",seed)
            if tiny_root is not None:
                register("tiny_near","near",seed,dataset="tinyimagenet",gen_flags=("--tiny-root",str(tiny_root)),stage="dataset_transfer")
                for policy in policies:run("dataset_transfer",policy,"tiny_near",seed)
        # Independent partition seeds and a common seed-level calibration unit.
        # Twenty calibration groups support a finite 95% marginal bound under exchangeability.
        fit_seeds=tuple(range(60,65));cal_seeds=tuple(range(65,85));test_seeds=tuple(range(85,90))
        strict_jobs=[]
        for seed in fit_seeds+cal_seeds:
            for regime in regimes:
                register("strict_"+regime,regime,seed,stage="impact_data_strict")
                strict_jobs.append(run("impact_data_strict","cached","strict_"+regime,seed,flags=("--sync-signal","multichannel","--sync-native-space","--sync-counterfactual","--sync-all-subsets")))
        strict_model=ROOT/"research_results"/("impact_strict-"+commit[:12]+".json")
        strict_fit=add("impact_fit_strict","fit",{"fit_seeds":list(fit_seeds),"cal_seeds":list(cal_seeds),"coverage":.95},
            [sys.executable,"scripts/fit_impact.py","--ledger",str(output.resolve()),"--output",str(strict_model),
             "--data-stage","impact_data_strict","--fit-seeds",*map(str,fit_seeds),"--cal-seeds",*map(str,cal_seeds),
             "--coverage",".95","--feature-map","quadratic","--ood-guard"],strict_jobs,[str(strict_model)])
        for seed,regime in itertools.product(test_seeds,regimes):
            tag="strict_"+regime
            register(tag,regime,seed,stage="confirmatory")
            for policy in ("full","random","oldest","cached","peer","own","server"):
                run("confirmatory",policy,tag,seed,eval_split="test")
            for extra in ((),("--sync-soft-budget",),("--sync-byte-cap","280000000","--sync-bootstrap-byte-cap","500000000")):
                run("confirmatory","adaptive",tag,seed,flags=("--sync-signal","multichannel","--sync-native-space","--sync-impact-model",str(strict_model),*extra),extra_deps=[strict_fit],eval_split="test")
            # Dedicated independent training seeds, not coupled to the partition seed.
            run("confirmatory","cached",tag,seed,eval_split="test",training_seed=seed+1000)
        # Byte-capped source-matched comparator: do not claim exact equality unless
        # actual serialized costs subsequently meet the declared tolerance.
        sources=[j for j in jobs if j["kind"]=="train" and j["stage"]=="threshold"]
        for job in sources:
            cfg=job["config"];out=Path(job["artifacts"][0]).parent
            schedule=ROOT/"research_results"/"byte_schedules"/(job["id"]+".json")
            dep=add("byte_matched","schedule",{"source":job["id"],"unit":"bytes"},[sys.executable,"scripts/extract_byte_schedule.py",str(out/"communication_events.jsonl"),"--output",str(schedule)],[job["id"]],[str(schedule)])
            run("byte_matched","random",cfg["regime"],cfg["partition_seed"],k=5,flags=("--sync-byte-schedule",str(schedule)),extra_deps=[dep])
        # Actual TCP loopback payload benchmark, no neural training.
        for size in (80,1024,65536,45000000):
            out=ROOT/"research_results"/"network_benchmarks"/f"{size}-{commit[:12]}.json"
            add("transport_benchmark","benchmark",{"size":size},[sys.executable,"scripts/benchmark_transport.py","--size",str(size),"--output",str(out)],artifacts=[str(out)])
        byte_dependencies=[j["id"] for j in jobs if j["kind"]=="train" and j["stage"] in ("byte_matched","threshold")]
        byte_report=ROOT/"research_results"/("matched_bytes-"+suite+"-"+commit[:12]+".json")
        add("postprocess","analysis",{"scope":"achieved_byte_matching"},[sys.executable,"scripts/compare_matched_bytes.py","--ledger",str(output.resolve()),"--output",str(byte_report)],byte_dependencies,[str(byte_report)])
        # Full postprocessing is dependency-gated; standalone scripts can still
        # analyze partial completed results without claiming campaign completion.
        training=[j["id"] for j in jobs if j["kind"]=="train"]
        results=ROOT/"research_results"/("analysis-"+suite+"-"+commit[:12])
        csv_file=results/"aggregate.csv"
        aggregate=add("postprocess","analysis",{"scope":"complete_campaign"},[sys.executable,"scripts/aggregate_results.py","--ledger",str(output.resolve()),"--output",str(csv_file)],training,[str(csv_file),str(csv_file.with_suffix(".paired.json"))])
        matches=results/"budget_matches.json"
        add("postprocess","analysis",{"scope":"budget_matching"},[sys.executable,"scripts/match_budgets.py","--ledger",str(output.resolve()),"--output",str(matches)],training,[str(matches)])
        fig_receipt=results/"figures"/"receipt.json"
        add("postprocess","analysis",{"scope":"figures"},[sys.executable,"scripts/plot_results.py","--input",str(csv_file),"--output",str(fig_receipt.parent)], [aggregate],[str(fig_receipt)])
    # Verify unique IDs and topological dependency order before writing.
    ordered=set()
    for job in jobs:
        if job["kind"]=="train":
            cmd=job["command"]
            required={"--sync-memory-profile":"uniform","--sync-aggregation":"complete","--sync-weighting":"current","-memory_size":"500","-memory_batch_size":"13","-algo":"FedAvg"}
            if job["config"]["backbone"]!=BACKBONE or "--sync-er" not in cmd or "--sync-local-capture" not in cmd or any(cmd.count(k)!=1 or cmd[cmd.index(k)+1]!=v for k,v in required.items()) or any(k in cmd for k in ("-V","-delta","--sync-queue-mode","--sync-reference-recovery","--sync-v-normalized-lr","--sync-balanced-sampler","replay_queue","mass_stratified")):
                raise RuntimeError("ledger violates fixed FedAvg + ER backbone")
        if job["id"] in ordered or not set(job["dependencies"])<=ordered:
            raise RuntimeError("invalid campaign dependency graph")
        ordered.add(job["id"])
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text("".join(json.dumps(job,sort_keys=True)+"\n" for job in jobs))
    counts={}
    for job in jobs:
        key=f'{job["stage"]}:{job["kind"]}'
        counts[key]=counts.get(key,0)+1
    print(json.dumps({"suite":suite,"jobs":len(jobs),"training_jobs":sum(j["kind"]=="train" for j in jobs),"counts":counts},indent=2))
    return jobs

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path)
    p.add_argument("--suite",choices=["core","pilot","extended","exhaustive","utility","comparisons","comparison_exhaustive","shift_domains","shift_interventions","shift_budgets","shift_alarms"],default="core")
    p.add_argument("--tiny-root",type=Path,help="Opt in to extracted TinyImageNet transfer runs")
    p.add_argument("--comparison-shard",help="S01:42 through S24:44, comparison_exhaustive only")
    p.add_argument("--require-shortlist",action="store_true");a=p.parse_args()
    shard=None
    if a.comparison_shard:
        sid,seed=a.comparison_shard.split(":");shard=(sid,int(seed))
    output=a.output or ROOT/"experiments"/({"core":"job_ledger.jsonl","pilot":"job_ledger_pilot.jsonl","extended":"job_ledger_extended.jsonl","exhaustive":"job_ledger_exhaustive.jsonl","utility":"job_ledger_utility.jsonl","comparisons":"job_ledger_comparisons.jsonl","comparison_exhaustive":"job_ledger_comparison_exhaustive.jsonl","shift_domains":"job_ledger_shift_domains.jsonl","shift_interventions":"job_ledger_shift_interventions.jsonl","shift_budgets":"job_ledger_shift_budgets.jsonl","shift_alarms":"job_ledger_shift_alarms.jsonl"}[a.suite])
    if shard and a.output is None:output=output.with_name(output.stem+"_"+shard[0]+"_seed"+str(shard[1])+output.suffix)
    build(output,a.tiny_root.resolve() if a.tiny_root else None,a.suite,a.require_shortlist,shard)
