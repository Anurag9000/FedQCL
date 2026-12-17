"""Causal exact coalition objectives on already transmitted typed reports.

Population matching uses declared aggregation weights for the report centroid;
it does not assert that nonlinear report summaries equal FedAvg predictions.
Worst-task coverage uses exact blockwise task grouping, and the ensemble is
a public-anchor prediction proxy, not a parameter aggregation counterfactual.
"""
from dataclasses import replace
from itertools import combinations
import math,re,json
import numpy as np
from .tier_a_reports import blocks,pooled_report,make_layout

CENTROID_KINDS=("tier_a_functional","tier_a_distributions","tier_a_ext_gradient_covariance","tier_a_ext_confusion")
WORST_TASK_KINDS=("tier_a_replay_loss","tier_a_prototypes","tier_a_ext_bidirectional_transfer","tier_a_ext_anchor_retention")
ENSEMBLE_KINDS=("tier_a_functional",)
MULTIWAY_OBJECTIVES=("multiway_js_match","multiway_hellinger_match")
OBJECTIVES=("centroid_match","worst_task","ensemble_balanced","ensemble_retention",*MULTIWAY_OBJECTIVES)
BARYCENTER_KINDS=("tier_a_distributions","tier_a_ext_confusion","tier_a_ext_mixture_occupancy","tier_a_ext_confusion_label_shift")
CENTROID_IDS=(1,2,6,8,10,11,12,13,14,15,16,17,18,21,22,26,28,29,32,34,35,36,39,40,42,45,47,50,51,52,57,58,59,60,61,63,67,69,74,77,79,81,84,85,86,87,91,95,96,97,98,100,103,107,108,109,115,116,117,134,154,159,169,170,171,172,173,174,175,181,184,192,194,199,200,202,203,205,212,219,220,230,231,232,237,239,243,246,247,250,251,)
WORST_TASK_IDS=(1,2,3,5,10,11,12,13,14,15,16,17,18,21,22,26,28,29,32,34,35,36,39,40,42,45,47,50,51,52,57,58,59,60,61,63,64,67,69,74,77,79,81,84,85,86,87,91,95,100,103,107,108,109,112,115,116,117,134,154,159,169,170,171,172,173,174,175,181,184,191,192,194,199,200,202,203,205,219,220,230,231,232,237,239,243,246,247,250,251,)
TYPED_PROFILE_IDS=(128,150,153,155,156,163,164,165,176,193,195,198,204,214,217,228,234,242,252,253,)
NEW_TASK_IDS=(49,62,65,80,140,166,167,168,179,182,183,185,186,189,196,215,221,222,227,240,241)
def supports_centroid_index(i,op):return i in CENTROID_IDS or i in TYPED_PROFILE_IDS or i in NEW_TASK_IDS or i==226
def supports_worst_task_index(i,op):return i in WORST_TASK_IDS or i in TYPED_PROFILE_IDS or i in NEW_TASK_IDS
def supports_objective(kind,op,objective):
    from .comparison_registry import signal_index
    try:i=signal_index(kind)
    except ValueError:return False
    if objective=="centroid_match":return supports_centroid_index(i,op)
    if objective=="worst_task":return supports_worst_task_index(i,op)
    if objective in MULTIWAY_OBJECTIVES:return supports_multiway(kind,op)
    return kind in ENSEMBLE_KINDS and op=="default"

def population_support_gap(population,selected):
    # Explicit population versus selected aggregation-weighted support
    # fractions; never conflate a single available contributor with full
    # population coverage.
    total=sum(r.aggregation_weight for r in population)
    weight=sum(r.aggregation_weight for r in selected)
    chosen={r.client for r in selected};gaps=[]
    for group in zip(*(blocks(r) for r in population)):
        a=sum(r.aggregation_weight for r,b in zip(population,group) if b[-2]>0)
        b=sum(r.aggregation_weight for r,z in zip(population,group) if z[-2]>0 and r.client in chosen)
        if a:gaps.append(abs(a/total-b/weight))
    return float(np.mean(gaps)) if gaps else 1.


def weighted_centroid(records,template):
    # Every descriptor block is supported only by reports with observations.
    # Weights reflect the model aggregation contract, not probe sample counts.
    result=[]
    for group in zip(*(blocks(r) for r in records)):
        n=group[0][2]
        active=[(r.aggregation_weight,b[-2],np.asarray(b[-1],dtype=float)) for r,b in zip(records,group) if b[-2]>0]
        count=sum(s for _,s,_ in active)
        if active:
            q=np.average([v for _,_,v in active],axis=0,weights=[w for w,_,_ in active])
            result.extend([float(count),*q.tolist()])
        else:result.extend([0.]*(n+1))
    return replace(template,client=-1,round=max(r.round for r in records),window="pooled",
                   counts=tuple(result),sample_count=sum(r.sample_count for r in records))

def aitchison_center(records,template):
    """Weighted geometric mean on union of observed positive coordinates.

    A coordinate zero in all contributing reports stays exactly zero. Other
    zeros receive a fixed 1e-6 additive replacement before closure.
    Missing whole blocks are not treated as observations of zeros.
    """
    if template.kind not in BARYCENTER_KINDS:raise ValueError("not a categorical composition")
    out=pooled_report(records,template,True)
    counts=[]
    for group in zip(*(blocks(r) for r in records)):
        n=group[0][2];metric=group[0][3]
        if metric not in ("js","tv"):raise ValueError("noncategorical barycenter block")
        valid=[(b[-2],np.asarray(b[-1],float)) for b in group if b[-2]>0]
        if not valid:counts.extend([0.]*(n+1));continue
        weights=[w for w,_ in valid];p=np.stack([v/v.sum() for _,v in valid]);active=(p>0).any(0)
        z=np.average(np.log(p[:,active]+1e-6),axis=0,weights=weights)
        q=np.zeros(n);q[active]=np.exp(z-z.max());q/=q.sum()
        counts.extend([float(sum(weights)),*q.tolist()])
    return replace(out,counts=tuple(counts))

def task_reports(r):
    if r is None or not r.valid():return {}
    groups={}
    for b in blocks(r):
        match=re.match(r"(?:task_|past_loss_)(\d+)(?:_|:|$)",b[0])
        if match is None:match=re.match(r"source\d+:target(\d+)(?:_|:|$)",b[0])
        if match is None:raise ValueError("block without explicit task")
        groups.setdefault(int(match.group(1)),[]).append(b)
    out={}
    for k,bb in groups.items():
        v=tuple(z for b in bb for z in (b[-2],*b[-1]))
        layout=json.loads(make_layout([b[:4] for b in bb],f"task:{k}:{r.space}").split(":",1)[1])
        original=json.loads(r.space.split(":",1)[1])
        if "comparison" in original:layout.update(comparison=original["comparison"],comparison_view=original["comparison_view"])
        q=replace(r,labels=tuple(range(len(v))),counts=v,space="tier_a:"+json.dumps(layout,sort_keys=True,separators=(",",":")))
        if q.valid():out[k]=q
    return out

def ensemble_score(records,retention):
    # Public rows ordered class-major, equal number per class; support equals
    # the number of images in each task. Derive labels from the report schema.
    grouped={}
    for r in records:
        for name,group,n,metric,s,v in blocks(r):
            if not s:continue
            rows=int(s);classes=n//rows
            if metric!="js" or rows<1 or n%rows or rows%classes:raise ValueError("unaligned public probabilities")
            p=np.asarray(v).reshape(rows,classes)
            if not np.allclose(p.sum(1),1,atol=1e-6):raise ValueError("unnormalized public rows")
            grouped.setdefault(name,[]).append((r.aggregation_weight,group,p))
    losses={"current":[],"past":[]}
    for items in grouped.values():
        # All selected reports must represent the same task block.
        if len(items)!=len(records):return None
        p=np.average([v for _,_,v in items],axis=0,weights=[w for w,_,_ in items])
        labels=np.repeat(np.arange(p.shape[1]),p.shape[0]//p.shape[1])
        losses[items[0][1]].append(float(-np.log(np.clip(p[np.arange(len(p)),labels],1e-12,1)).mean()))
    if not losses["current"]:return None
    cur=float(np.mean(losses["current"]))
    if not losses["past"]:return cur
    past=max(losses["past"]) if retention else float(np.mean(losses["past"]))
    return (cur+past)/2

def supports_multiway(kind,op):
    from .comparison_registry import signal_index,native_operators,compatible_block
    try:i=signal_index(kind)
    except ValueError:return False
    if i in (2,6,21):return op=="default"
    # The hurdle native object contains a finite positive submeasure;
    # append its zero atom to recover the full activation distribution.
    if i==102:return op=="hellinger_kantorovich"
    # JS is the canonical selector for the histogram/probability native
    # view, not an independent hyperparameter of the coalition objective.
    return op=="js" and op in native_operators(i) and any(
        compatible_block(op,m,kind) for m in ("js","tv","comparison_hist","comparison_probability_rows"))

def multiway_probability(records,width,objective,normalizer):
    w=np.asarray([r[0] for r in records],float);w/=w.sum()
    p=np.asarray([r[1] for r in records],float).reshape(len(records),-1,width)
    if not np.isfinite(p).all() or np.any(p<0) or np.any(p.sum(-1)<=0):raise ValueError("invalid multiway probability rows")
    p=p/p.sum(-1,keepdims=True)
    mean=np.einsum("i,ijk->jk",w,p)
    if objective=="multiway_js_match":
        from scipy.special import xlogy
        H=lambda v:-np.sum(xlogy(v,v),axis=-1)
        spread=np.maximum(0.,H(mean)-w@H(p))/normalizer
    else:
        spread=1-np.linalg.norm(np.einsum("i,ijk->jk",w,np.sqrt(p)),axis=1)
    return mean,spread

def multiway_match(population,selected,objective):
    from .comparators import prob_distance
    chosen={r.client for r in selected};missing=0.;groups={}
    total_weight=sum(r.aggregation_weight for r in population)
    selected_weight=sum(r.aggregation_weight for r in selected)
    for group in zip(*(blocks(r) for r in population)):
        _,label,n,metric,_,_=group[0]
        if metric not in ("js","tv","comparison_hist","comparison_probability_rows","comparison_submass"):continue
        width=8 if metric=="comparison_hist" else 4 if metric=="comparison_probability_rows" else n
        all_rows=[(r.aggregation_weight,b[-1]) for r,b in zip(population,group) if b[-2]>0]
        subset=[(r.aggregation_weight,b[-1]) for r,b in zip(population,group) if b[-2]>0 and r.client in chosen]
        if not all_rows:continue
        if metric=="comparison_submass":
            def with_zero(items):
                return [(w,np.r_[max(0.,1-sum(v)),v]) for w,v in items]
            all_rows=with_zero(all_rows);subset=with_zero(subset);width=n+1
        if population[0].kind=="tier_a_functional":
            from .tier_a_reports import probability_row_width
            widths=[probability_row_width(population[0].kind,n,v) for _,v in all_rows]
            if widths[0] is None or any(z!=widths[0] for z in widths):raise ValueError("unaligned prediction rows")
            width=widths[0]
        elif population[0].kind=="tier_a_ext_graylevel_cooccurrence":width=64
        if not subset:missing+=1;continue
        # Match observed population support separately from probability geometry.
        missing+=abs(sum(w for w,_ in all_rows)/total_weight-sum(w for w,_ in subset)/selected_weight)
        normalizer=math.log(max(2,len(all_rows)))
        a,u=multiway_probability(all_rows,width,objective,normalizer)
        b,v=multiway_probability(subset,width,objective,normalizer)
        op="js" if objective=="multiway_js_match" else "hellinger"
        score=.5*(np.mean([prob_distance(op,x,y) for x,y in zip(a,b)])+np.mean(np.abs(u-v)))
        groups.setdefault(label,[]).append(float(score))
    return missing,float(np.mean([np.mean(v) for v in groups.values()])) if groups else math.inf

def select(ids,last,due,reports,k,objective):
    from .policies import distance,priority
    from .tier_a_reports import support_fraction
    ids=tuple(sorted(ids));k=min(k,len(ids));mandatory=tuple(due[:k])
    valid={i:r for i in ids if (r:=reports.get(i)) is not None and r.valid()}
    allowed=CENTROID_KINDS if objective=="centroid_match" else WORST_TASK_KINDS if objective=="worst_task" else ENSEMBLE_KINDS
    if any(not supports_objective(r.kind,json.loads(r.space.split(":",1)[1]).get("comparison","default"),objective) for r in valid.values()):raise ValueError("incompatible research objective")
    template=next(iter(valid.values()),None)
    if template is not None and any((r.kind,r.space,r.labels,r.task)!=(template.kind,template.space,template.labels,template.task) for r in valid.values()):
        raise ValueError("unaligned coalition reports")
    target=weighted_centroid(list(valid.values()),template) if objective=="centroid_match" and valid else None
    tasks={i:task_reports(r) for i,r in valid.items()} if objective=="worst_task" else {}
    task_ids=sorted(set().union(*(set(v) for v in tasks.values())))
    def cost(s):
        unknown=sum(i not in s and i not in valid for i in ids)
        selected=[valid[i] for i in s if i in valid]
        tie=tuple(sorted(priority(i,last) for i in s))
        if not selected:
            if objective=="worst_task":return unknown,math.inf,math.inf,math.inf,math.inf,tie
            if objective=="centroid_match":return unknown,math.inf,math.inf,math.inf,tie
            return unknown,math.inf,math.inf,tie
        if objective in MULTIWAY_OBJECTIVES:
            missing,value=multiway_match(list(valid.values()),selected,objective)
            return unknown,missing,value,tie
        if objective=="centroid_match":
            q=distance(target,weighted_centroid(selected,template))
            return unknown,population_support_gap(list(valid.values()),selected),int(q is None),0. if q is None else q,tie
        if objective=="worst_task":
            errors=[];incomparable=0;partial=0.
            for t in task_ids:
                ds=[]
                for i in ids:
                    if i in s or i not in valid:continue
                    if t not in tasks.get(i,{}):incomparable+=1;continue
                    opts=[(1-support_fraction(tasks[i][t],tasks[j][t]),distance(tasks[i][t],tasks[j][t])) for j in s if t in tasks.get(j,{})]
                    comparable=[v for v in opts if v[1] is not None]
                    if comparable:
                        gap,value=min(comparable);partial+=gap;ds.append(value)
                    else:incomparable+=1
                errors.append(sum(ds)/len(ds) if ds else 0.)
            return unknown,incomparable,partial,max(errors,default=0.),sum(errors),tie
        q=ensemble_score(selected,objective=="ensemble_retention")
        return unknown,math.inf if q is None else q,0.,tie
    rest=[i for i in ids if i not in mandatory]
    return tuple(sorted(min((mandatory+s for s in combinations(rest,k-len(mandatory))),key=cost)))
