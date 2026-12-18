"""Offline diagnostics for verified comparison trajectories.

No per-round inference or unobserved subset extrapolation. Public-anchor
calibration and acquisition are descriptive for the reserved probe population.
"""
from itertools import combinations
from math import factorial
from collections import defaultdict
from pathlib import Path
import json,math
import numpy as np

_LEGACY_ALL_SUBSET_ALIASES=("B-RANDOM","A145-M1","A145-M2","A145-M3","A146-M3","U03-A06-M3","U04-A112-M3")

def all_subset_selectors():
    from campaign_matrix import canonical_selector
    return tuple("selection-random" if x=="B-RANDOM" else canonical_selector(x) for x in _LEGACY_ALL_SUBSET_ALIASES)

def rows(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]

def attribution(values,ids):
    ids=tuple(ids);n=len(ids);allsets={frozenset(s) for k in range(n+1) for s in combinations(ids,k)}
    if set(values)!=allsets:raise ValueError("exact attribution requires full subset lattice")
    if not all(math.isfinite(v) for v in values.values()):raise ValueError("nonfinite coalition value")
    phi={}
    for i in ids:
        others=[j for j in ids if j!=i]
        phi[i]=sum(factorial(k)*factorial(n-k-1)/factorial(n)*(values[frozenset(s)|{i}]-values[frozenset(s)])
                   for k in range(n) for s in combinations(others,k))
    interactions={}
    for i,j in combinations(ids,2):
        others=[a for a in ids if a not in (i,j)]
        interactions[f"{i}:{j}"]=sum(factorial(k)*factorial(n-k-2)/factorial(n-1)*
             (values[frozenset(s)|{i,j}]-values[frozenset(s)|{i}]-values[frozenset(s)|{j}]+values[frozenset(s)])
             for k in range(n-1) for s in combinations(others,k))
    residual=sum(phi.values())-(values[frozenset(ids)]-values[frozenset()])
    if abs(residual)>1e-8*max(1.,abs(values[frozenset(ids)]),abs(values[frozenset()])):raise ValueError("Shapley efficiency")
    return {"shapley":phi,"pair_interactions":interactions,"efficiency_residual":residual}

def coalition_rows(cf,ids,strict=False):
    groups=defaultdict(list)
    for row in cf:groups[row["round"]].append(row)
    for r,group in sorted(groups.items()):
        if len(group)!=2**len(ids):
            if strict:raise ValueError("required complete coalition table absent")
            continue
        table={frozenset(v["subset"]):v for v in group}
        task=group[0]["task"]
        if len(table)!=len(group) or any(v["task"]!=task for v in group):raise ValueError("invalid coalition table")
        measures={"current":lambda v:-v["current_loss"]}
        if task>0:measures["past_mean"]=lambda v:-v["past_loss"]
        for k in range(task+1):measures[f"task_{k}"]=lambda v,k=k:-next(x["loss"] for x in v["task_metrics"] if x["task"]==k)
        for name,fn in measures.items():
            yield {"round":r,"task":task,"utility":name,"value_scale":"negative validation loss",**attribution({s:fn(v) for s,v in table.items()},ids)}

def association(x,y):
    from scipy.stats import spearmanr
    if len(x)<3 or len(set(x))<2 or len(set(y))<2:return {"n":len(x),"spearman":None}
    return {"n":len(x),"spearman":float(spearmanr(x,y).statistic)}

def lead_lag(series,metrics):
    by={(x["round"],x["task"]):x["loss"] for x in metrics}
    out={}
    for key,fun in (("current",lambda t:[t]),("past",lambda t:list(range(t)))):
        for lag in (0,1,2):
            xx=[];yy=[];control=[]
            for r,t,d in series:
                tasks=fun(t)
                if d is None or not tasks:continue
                # Avoid task-boundary confounds for the current task.
                if (r+lag,t) not in by or (r+lag-1,t) not in by:continue
                if any((r+lag,k) not in by or (r+lag-1,k) not in by for k in tasks):continue
                z=float(np.mean([by[r+lag,k]-by[r+lag-1,k] for k in tasks]))
                xx.append(d);yy.append(z);control.append(t)
            # Negative temporal control: reverse loss increments within each task,
            # preserving the marginal distribution. Descriptive, not a null test.
            rev=list(yy)
            for t in set(control):
                indices=[i for i,v in enumerate(control) if v==t]
                for i,j in zip(indices,indices[::-1]):rev[i]=yy[j]
            out[f"{key}_lag_{lag}"]={"observed":association(xx,yy),"reversed_within_task_control":association(xx,rev)}
    return out

def missing_bounds(values,total):
    if total<1 or len(values)>total or any(not 0<=v<=1 for v in values):raise ValueError("invalid bounded distance opportunities")
    a=sum(values)
    return {"observed_pairs":len(values),"possible_pairs":total,"mean_observed":a/len(values) if values else None,
            "lower_mean_bound":a/total,"upper_mean_bound":(a+total-len(values))/total}

def probabilities(report):
    from flcore.sync.tier_a_reports import blocks
    if report.kind!="tier_a_functional":return
    for name,group,n,metric,s,v in blocks(report):
        if not s:continue
        if metric!="js" or int(s)!=s or n%int(s):raise ValueError("misaligned probability rows")
        p=np.asarray(v,dtype=float).reshape(int(s),-1);classes=p.shape[1]
        if len(p)%classes or not np.allclose(p.sum(1),1,atol=1e-6):raise ValueError("invalid public probabilities")
        y=np.repeat(np.arange(classes),len(p)//classes)
        yield int(name.split("_")[1]),p,y

def brier_components(p,y):
    p=np.asarray(p,float);y=np.asarray(y,int);N,C=p.shape
    truth=np.eye(C)[y];prior=truth.mean(0)
    bins=np.minimum(3,(p.max(1)*4).astype(int));labels=p.argmax(1)*4+bins
    reliability=resolution=grouped=0.
    for b in np.unique(labels):
        mask=labels==b;w=mask.mean();q=p[mask].mean(0);obs=truth[mask].mean(0)
        reliability+=w*float(np.sum((q-obs)**2));resolution+=w*float(np.sum((obs-prior)**2))
        grouped+=float(np.sum((q-truth[mask])**2))/N
    uncertainty=float(np.sum(prior*(1-prior)))
    raw=float(np.sum((p-truth)**2)/N)
    if abs(grouped-(reliability-resolution+uncertainty))>1e-8:raise ValueError("Brier decomposition identity")
    return {"raw_brier":raw,"grouped_brier":grouped,"reliability":reliability,"resolution":resolution,
            "uncertainty":uncertainty,"grouping_residual":raw-grouped}

def km(events):
    # Each pair is (observed duration, event). Ties handled with events before censoring.
    at=len(events);surv=1.;out=[]
    for t in sorted({v[0] for v in events}):
        d=sum(v==(t,True) for v in events);c=sum(v==(t,False) for v in events)
        if at:surv*=1-d/at
        out.append({"time":t,"at_risk":at,"events":d,"censored":c,"survival":surv});at-=d+c
    return out

def survival(history,start):
    # Only contiguous sequences starting at task onset. Stop at first missing
    # observation rather than pretending later observed mastery is exact onset.
    if not history or start not in history:return None
    r=start
    while r+1 in history:r+=1
    vals=np.stack([history[j] for j in range(start,r+1)]);events={}
    for name in ("first_correct","sustained_two"):
        test=vals if name=="first_correct" else np.concatenate((np.zeros_like(vals[:1]),vals[1:]&vals[:-1]))
        found=test.any(0);first=test.argmax(0)
        events[name]=[(int(first[i])+1,True) if found[i] else (len(vals),False) for i in range(vals.shape[1])]
    return events

def detector_availability(decisions):
    """Distinguish absent novelty from actual nonmandatory selections.

    No bootstrap or mandatory selection is attributed to a fallback.
    The observed selection counts are descriptive, not causal attribution
    of what would have been selected under a different policy.
    """
    from collections import Counter
    detector=[];eligible=eligible_unscored=selected=selected_unscored=mandatory_unscored=0
    for dec in decisions:
        if "score_filter_diagnostics" in dec:diagnostics=dec["score_filter_diagnostics"]
        elif "multivariate_diagnostics" in dec:diagnostics=dec["multivariate_diagnostics"]
        else:continue
        if dec["round"]==0:continue
        due=set(map(int,dec.get("due",[])));chosen=set(map(int,dec["selected"]))
        scores=dec["scores"]
        for raw_id in dec["available"]:
            i=int(raw_id);d=diagnostics.get(str(i),diagnostics.get(i)) or {}
            d=dict(d)
            # Normalize legacy multivariate receipt semantics for analysis.
            if "fit_count" in d and "observed_streak" not in d:
                d["effective_history"]=max(0,d.get("effective_history",0)-d["fit_count"])
            detector.append(d)
            unknown=scores.get(str(i),scores.get(i)) is None
            if i in due:
                mandatory_unscored+=int(i in chosen and unknown)
                continue
            eligible+=1;eligible_unscored+=int(unknown)
            selected+=int(i in chosen);selected_unscored+=int(i in chosen and unknown)
    if not detector:return None
    return {"opportunities":len(detector),"observed":sum(bool(v.get("observed")) for v in detector),
        "informative":sum(bool(v.get("informative")) for v in detector),
        "uninformative_fraction":sum(not v.get("informative") for v in detector)/len(detector),
        "nonmandatory_opportunities":eligible,"nonmandatory_unscored":eligible_unscored,
        "nonmandatory_unscored_fraction":eligible_unscored/eligible if eligible else None,
        "nonmandatory_selected":selected,"nonmandatory_selected_without_score":selected_unscored,
        "nonmandatory_selected_without_score_fraction":selected_unscored/selected if selected else None,
        "mandatory_selected_without_score":mandatory_unscored,
        "effective_history":dict(Counter(str(v.get("effective_history",0)) for v in detector)),
        "resets":dict(Counter(v["reset"] for v in detector if v.get("reset")))}

def decision_agreement(candidate,reference):
    """Matched realized decisions, not counterfactual policy equivalence."""
    def index(seq):
        result={}
        for d in seq:
            k=(d["round"],d.get("task"),tuple(sorted(map(int,d["available"]))))
            if k in result:raise ValueError("duplicate decision identity")
            result[k]=d
        return result
    a,b=index(candidate),index(reference)
    matches=sorted(a.keys()&b.keys(),key=lambda k:k[0])
    jaccard=[];exact=0;mask_total=mask_equal=common=0;rank=[]
    for k in matches:
        x,y=a[k],b[k]
        if k[0]==0:continue
        # Both policies' mandatory clients are excluded from the voluntary comparison.
        due=set(map(int,x.get("due",[])))|set(map(int,y.get("due",[])))
        sx=set(map(int,x["selected"]))-due;sy=set(map(int,y["selected"]))-due
        jaccard.append(len(sx&sy)/len(sx|sy) if sx|sy else 1.)
        exact+=int(sx==sy)
        xx=[];yy=[]
        for i in set(k[2])-due:
            u=x.get("scores",{}).get(str(i),x.get("scores",{}).get(i))
            v=y.get("scores",{}).get(str(i),y.get("scores",{}).get(i))
            ux=u is not None and math.isfinite(float(u));vy=v is not None and math.isfinite(float(v))
            mask_total+=1;mask_equal+=int(ux==vy)
            if ux and vy:xx.append(float(u));yy.append(float(v));common+=1
        rho=association(xx,yy)["spearman"]
        if rho is not None:rank.append(rho)
    n=len(jaccard)
    return {"scope":"realized matched-round descriptive agreement; not causal equivalence",
        "matched_nonbootstrap_rounds":n,"unmatched_rounds":len(a.keys()^b.keys()),
        "voluntary_exact_fraction":exact/n if n else None,
        "voluntary_mean_jaccard":float(np.mean(jaccard)) if n else None,
        "score_mask_agreement":mask_equal/mask_total if mask_total else None,
        "common_finite_scores":common,"rank_rounds":len(rank),
        "mean_within_round_spearman":float(np.mean(rank)) if rank else None}

def native_report_replay(rounds):
    """Bounded fixed-object replay of inexpensive registered comparators.

    Reuse only valid logged pre-admission reports and compare identical block
    eligibility masks. No raw data, future reference, or alternative extractor.
    One eligible round per task; both directions are retained.
    """
    from types import SimpleNamespace
    from flcore.sync.decision_audit import report
    from flcore.sync.comparators import wrap
    from flcore.sync.policies import distance
    from flcore.sync.tier_a_reports import blocks
    from flcore.sync.comparison_registry import native_operators,compatible_block,ORIGINAL_KINDS
    from flcore.sync.expanded_registry import ALL_KINDS
    kinds=(*ORIGINAL_KINDS,*ALL_KINDS);seen=set();out=[]
    panel=("tv","js","kl","hellinger","neyman_chi2","ks","quantile_w1","quantile_w2","gaussian_kl","gaussian_ot","profile_l1","standardized_rms")
    for rr in rounds:
        task=rr["task"]
        if task in seen:continue
        values=[report(v) for v in rr["sampled_reports"].values() if v is not None]
        values=[v for v in values if v.valid() and v.metric=="tier_a" and v.round==rr["round"] and v.task==task]
        if len(values)<2:continue
        x=values[0]
        if x.kind not in kinds or any(v.kind!=x.kind or v.space!=x.space for v in values):continue
        layout=json.loads(x.space.split(":",1)[1]);source=layout.get("comparison","default")
        metrics=[m for _,_,_,m,_,_ in blocks(x)]
        mask=tuple(True for _ in metrics) if source=="default" else tuple(compatible_block(source,m,x.kind) for m in metrics)
        ops=[o for o in panel if o!=source and o in native_operators(kinds.index(x.kind)+1) and tuple(compatible_block(o,m,x.kind) for m in metrics)==mask]
        if not ops:continue
        pairs=[(i,j) for i in range(len(values)) for j in range(len(values)) if i!=j]
        base=[distance(values[i],values[j]) for i,j in pairs]
        for op in ops:
            converted=[wrap(v,None,SimpleNamespace(sync_comparison=op,sync_comparison_view="native")) for v in values]
            alt=[distance(converted[i],converted[j]) for i,j in pairs]
            both=[(float(a),float(b)) for a,b in zip(base,alt) if a is not None and b is not None]
            xx=[a for a,b in both];yy=[b for a,b in both]
            out.append({"task":task,"round":rr["round"],"source":source,"alternative":op,
                        "directed_pairs":len(pairs),"common_pairs":len(both),
                        "availability_agreement":sum((a is None)==(b is None) for a,b in zip(base,alt))/len(pairs),
                        "mean_absolute_difference":float(np.mean(np.abs(np.asarray(xx)-np.asarray(yy)))) if both else None,
                        **association(xx,yy)})
        seen.add(task)
    return out

def matched_key(cfg,selector):
    return (selector,*(cfg.get(k) for k in ("setting_id","partition_seed","stream_spec_sha256","clients","mechanism","selection_mode","k","threshold","learning_rate","max_skip")))

def trajectory(root,cfg,rounds=None,metrics=None):
    from flcore.sync.decision_audit import report
    from flcore.sync.policies import distance
    root=Path(root);rounds=rows(root/"rounds.jsonl") if rounds is None else rounds
    metrics=rows(root/"server_metrics.jsonl") if metrics is None else metrics
    series=[];bounds=[];brier=[];history=defaultdict(dict)
    for rr in rounds:
        ids=tuple(rr["available"]);reports={int(i):report(v) for i,v in rr["sampled_reports"].items()}
        valid={i:v if v is not None and v.valid() else None for i,v in reports.items()}
        if cfg["mechanism"]!="baseline":
            ds=[float(v) for i,j in combinations(ids,2) if (v:=distance(valid.get(i),valid.get(j))) is not None]
            q=missing_bounds(ds,len(ids)*(len(ids)-1)//2)
            bounds.append(q);series.append((rr["round"],rr["task"],q["mean_observed"]))
        for i,v in valid.items():
            if v is None or v.kind!="tier_a_functional":continue
            for k,p,y in probabilities(v):
                brier.append(brier_components(p,y))
                history[i,k][rr["round"]]=(p.argmax(1)==y)
    start={rr["task"]:min(v["round"] for v in rounds if v["task"]==rr["task"]) for rr in rounds}
    events=defaultdict(list);excluded=0
    for (i,k),h in history.items():
        z=survival(h,start[k])
        if z is None:excluded+=1;continue
        for key,val in z.items():events[k,key].extend(val)
    decision_path=root/"decisions.jsonl"
    effective=detector_availability(rows(decision_path)) if decision_path.is_file() else None
    receipts=[v["effective_configuration"] for rr in rounds for v in rr.get("probe_cost",{}).values() if "effective_configuration" in v]
    usage={"observations":len(receipts),"reports_present":sum(v["report_present"] for v in receipts),"cap_usage":{k:{"observed":sum(k in v for v in receipts),"binding":sum(bool(v.get(k,{}).get("cap_binding")) for v in receipts),"sampled":sum(v.get(k,{}).get("sampled",0) for v in receipts)} for k in ("local","replay")},"compactor_blocks":sum(v["compactor_blocks"] for v in receipts),"compacted_blocks":sum(v["compacted_blocks"] for v in receipts)} if receipts else None
    return {"scope":"descriptive within trajectory; no independent-round p-values","detector_availability":effective,"effective_configuration":usage,
            "missing_distance_bounds":{k:float(np.mean([v[k] for v in bounds])) for k in ("lower_mean_bound","upper_mean_bound")} if bounds else None,
            "available_pair_fraction":sum(v["observed_pairs"] for v in bounds)/sum(v["possible_pairs"] for v in bounds) if bounds else None,
            "lead_lag":lead_lag(series,metrics),
            "public_brier":{k:float(np.mean([v[k] for v in brier])) for k in brier[0]} if brier else None,
            "public_brier_blocks":len(brier),
            "acquisition_survival":{f"task_{k}:{name}":km(v) for (k,name),v in events.items()},
            "excluded_noninitial_anchor_histories":excluded,"native_report_replay":native_report_replay(rounds)}

def diagnostics(train,out):
    import re
    from functools import lru_cache
    defaults={matched_key(j["config"],j["config"].get("legacy_selector_id",j["config"]["selector_id"])):Path(j["artifacts"][0]).parent for j in train if re.fullmatch(r"A\d+-M[123]",j["config"].get("legacy_selector_id",j["config"]["selector_id"]))}
    @lru_cache(maxsize=32)
    def decisions(root):
        path=root/"decisions.jsonl"
        return rows(path) if path.is_file() else None
    with (Path(out)/"research_outcomes.jsonl").open("w") as stream,(Path(out)/"research_coalition_attribution.jsonl").open("w") as attribution_file:
        for job in train:
            cfg=job["config"];root=Path(job["artifacts"][0]).parent
            common={k:cfg[k] for k in ("experiment_id","selector_id","canonical_selector_name","legacy_selector_id","signal_name","reference_mode","comparison_operator","selection_policy","setting_id","partition_seed") if k in cfg}
            result=trajectory(root,cfg)
            legacy=cfg.get("legacy_selector_id",cfg["selector_id"])
            match=re.search(r"A\d+-M[123]",legacy)
            ref=defaults.get(matched_key(cfg,match.group(0))) if match and match.group(0)!=legacy else None
            a,b=decisions(root),decisions(ref) if ref is not None else None
            result["matched_default_agreement"]=decision_agreement(a,b) if a is not None and b is not None else None
            stream.write(json.dumps({**common,**result},allow_nan=False)+"\n")
            if cfg.get("all_subsets"):
                cf=rows(root/"counterfactuals.jsonl")
                for x in coalition_rows(cf,tuple(range(cfg["clients"])),True):
                    attribution_file.write(json.dumps({**common,**x},allow_nan=False)+"\n")
