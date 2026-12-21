"""Poolable, support-aware reports. No raw examples enter the wire payload."""
import json,math
from dataclasses import replace
from functools import lru_cache

@lru_cache(maxsize=256)
def valid_matrix(v,metric):
    """Finite common-coordinate matrix with scale-aware roundoff tolerance."""
    import numpy as np
    a=np.asarray(v,dtype=float)
    if metric=="covmom":
        d=(math.isqrt(1+4*len(a))-1)//2
        m=a[:d];raw=a[d:].reshape(d,d);a=raw-np.outer(m,m)
        scale=max(1.,float(np.max(np.abs(raw))),float(np.max(np.abs(m)))**2)
    else:
        d=math.isqrt(len(a))
        if d*d!=len(a):return False
        a=a.reshape(d,d);scale=max(1.,float(np.max(np.abs(a))))
    tol=2e-5*scale
    if not np.allclose(a,a.T,atol=tol,rtol=0):return False
    if metric=="comparison_resistance":
        if np.max(np.abs(np.diag(a)))>tol or a.min()<-tol:return False
        J=np.eye(d)-np.ones((d,d))/d;a=-.5*J@a@J
    if metric=="comparison_graph_diffusion":
        if a.min()<-tol or not np.allclose(a.sum(1),1.,atol=2e-5,rtol=0):return False
    return bool(np.linalg.eigvalsh((a+a.T)/2).min()>=-tol)

def make_layout(blocks,coordinate):
    return "tier_a:"+json.dumps({"blocks":blocks,"coordinate":coordinate},sort_keys=True,separators=(",",":"))

def blocks(report):
    offset=0
    for name,group,n,metric in json.loads(report.space.split(":",1)[1])["blocks"]:
        support=report.counts[offset]
        yield name,group,n,metric,support,report.counts[offset+1:offset+1+n]
        offset+=n+1
    if offset!=len(report.counts):raise ValueError("report length")

# Native profile coordinate counts; these are response axes, not arbitrary vectors.
PROFILE_WIDTHS={
    "tier_a_ext_reference_interpolation_barrier":5,
    "tier_a_ext_last_download_interpolation":5,
    "tier_a_ext_attribution_faithfulness":3,
    "tier_a_ext_functional_low_rank_sensitivity":4,
    "tier_a_ext_conformal_set_behavior":3,
    "tier_a_ext_intervention_dose_response":3,
    "tier_a_ext_subnetwork_sufficiency_frontier":3,
    "tier_a_ext_feature_necessity_frontier":3,
    "tier_a_ext_fake_quantization_response":2,
    "tier_a_ext_cross_stage_gain_curvature":3,
    "tier_a_ext_layer_jacobian_transport":4,
    "tier_a_ext_reference_partial_transport":3,
    "tier_a_ext_searched_decision_boundary":4,
    "tier_a_ext_module_formation_stability":496,
    "tier_a_ext_calibration_slope_intercept":5,
    "tier_a_ext_conditional_conformal_coverage":3,
    "tier_a_ext_cross_layer_drift_amplification":32,
    "tier_a_ext_density_ratio_ess":3,
    "tier_a_ext_directional_reference_coverage":3,
    "tier_a_ext_conditional_residual_utilization":4,
    "tier_a_ext_restricted_dynamical_isometry":4,
}
def probability_row_width(kind,n,v):
    """Recover fixed public-row geometry independently of pooled support weights."""
    if n!=len(v) or n<1 or any(not math.isfinite(x) or x<0 for x in v) or sum(v)<=0:return None
    if kind=="tier_a_functional":
        rows=round(sum(v))
        if rows<1 or n%rows or abs(sum(v)-rows)>2e-5*max(1,rows):return None
        width=n//rows
        if width<2 or any(abs(sum(v[j:j+width])-1)>2e-5 for j in range(0,n,width)):return None
        return width
    if kind=="tier_a_ext_support_coverage":
        if n%4 or any(abs(sum(v[j:j+4])-1)>2e-5 for j in range(0,n,4)):return None
        return 4
    if kind=="tier_a_ext_graylevel_cooccurrence":
        if n!=128 or any(abs(sum(v[j:j+64])-.5)>2e-5 for j in (0,64)):return None
        return 64
    return n

def valid_layout(report):
    try:
        if not report.space.startswith("tier_a:"):return False
        layout=json.loads(report.space.split(":",1)[1]);op=layout.get("comparison")
        if op is not None:
            from .comparison_registry import compatible_block
            if layout.get("comparison_view")!="native":return False
        names=set();available=False
        for name,group,n,metric,support,v in blocks(report):
            if name in names or group not in ("current","past") or type(n)!=int or n<1 or len(v)!=n or support<0 or not math.isfinite(support):return False
            names.add(name)
            if any(not math.isfinite(x) for x in v):return False
            if metric=="moments" and n%2==0 and support:
                d=n//2
                if any(b<a*a-2e-5*max(1.,abs(b),a*a) for a,b in zip(v[:d],v[d:])):return False
            if metric=="comparison_quantiles" and n%5==0 and support:
                d=n//5
                if any(v[j*d+k]>v[(j+1)*d+k]+1e-7 for j in range(4) for k in range(d)):return False
            if metric=="comparison_profile":
                if op in ("persistence_image_l1","persistence_image_l2") and (n!=128 or (support and min(v)<0)):
                    return False
                width=PROFILE_WIDTHS.get(report.kind)
                signed=False
                if report.kind=="tier_a_ext_calibration_slope_intercept":
                    if name.endswith((":calibration_signed_residual",":calibration_squared_residual")):
                        if op not in (None,"profile_l1"):return False
                        width=1;signed=name.endswith(":calibration_signed_residual")
                if width is not None and n!=width:return False
                if support and report.kind in ("tier_a_ext_conformal_set_behavior","tier_a_ext_conditional_conformal_coverage","tier_a_ext_searched_decision_boundary","tier_a_ext_calibration_slope_intercept") and any(x<(-1-1e-7 if signed else 0) or x>1+1e-7 for x in v):return False
                if support and (name.endswith(":search_survival") or (report.kind in ("tier_a_ext_conformal_set_behavior","tier_a_ext_conditional_conformal_coverage") and name.endswith((":coverage",":relative_size")))) and any(b>a+1e-7 for a,b in zip(v,v[1:])):return False
            if metric in ("js","tv") and support:
                if report.kind in ("tier_a_ext_copula","tier_a_ext_activation_pattern_rarity") and (n!=64 or abs(sum(v)-1)>2e-5):return False
                if report.kind=="tier_a_ext_feature_birth_death" and (n!=4 or abs(sum(v)-1)>2e-5):return False
                if report.kind=="tier_a_ext_searched_decision_boundary" and (n!=5 or abs(sum(v)-1)>2e-5):return False
                fixed={"tier_a_ext_local_binary_texture":256,"tier_a_ext_edge_orientation":8,"tier_a_ext_reference_pit":10,"tier_a_ext_calibration_errors":4,"tier_a_ext_weight_sign_magnitude_coupling":3,"tier_a_ext_conditional_quantile_residual":10,"tier_a_ext_discrete_pid_imin":4}.get(report.kind)
                if fixed is not None and (n!=fixed or abs(sum(v)-1)>2e-5):return False
                if report.kind=="tier_a_ext_activation_patterns" and (n<2 or n>256 or n&(n-1) or abs(sum(v)-1)>2e-5):return False
                if report.kind=="tier_a_ext_activation_spectrum" and abs(sum(v)-1)>2e-5:return False
                if probability_row_width(report.kind,n,v) is None:return False
                # Unpooled public probe support is the actual row count.
                if report.kind=="tier_a_functional" and report.client>=0 and report.window not in ("ew_reference","pooled"):
                    if abs(sum(v)-support)>2e-5*max(1,support):return False
            if metric not in ("relative","moments","js","unit_l1","optional_unit_l1","bounded_l2","bounded_l1","cka","tv","covmom","comparison_hist","comparison_psd","comparison_path","comparison_quantiles","comparison_probability_rows","comparison_rff","comparison_quantile_grid","comparison_quantile_rows","uncertain_mean","comparison_persistence_landscape","comparison_betti","comparison_graph_diffusion","comparison_heat_trace","comparison_submass","comparison_anchor_matrix","comparison_silhouette","comparison_resistance","comparison_profile","comparison_location_scale") or (metric=="moments" and n%2):return False
            if metric=="comparison_location_scale" and (n%2 or (support and min(v[n//2:])<0)):return False
            if metric=="covmom" and (math.isqrt(1+4*n)**2!=1+4*n or (math.isqrt(1+4*n)-1)%2):return False
            if metric=="comparison_hist" and (n%8 or (support and (min(v)<0 or any(abs(sum(v[j:j+8])-1)>1e-6 for j in range(0,n,8))))):return False
            if metric=="comparison_psd" and math.isqrt(n)**2!=n:return False
            if metric=="comparison_path" and n%6:return False
            if metric=="comparison_quantiles" and n%5:return False
            if metric=="uncertain_mean" and (n!=2 or (support and (support<2 or abs(v[0])>1+1e-8 or v[1]<v[0]**2-1e-7 or v[1]>1+1e-8))):return False
            if metric=="comparison_quantile_rows":
                from .comparison_registry import CHANNEL_QUANTILE_WIDTH
                width=CHANNEL_QUANTILE_WIDTH
                if n%width or (support and any(
                    v[j+k]>v[j+k+1] for j in range(0,n,width) for k in range(width-1)
                )):return False
            if metric=="comparison_quantile_grid" and (n not in (11,21,41) or (support and any(a>b for a,b in zip(v,v[1:])))):return False
            if metric=="comparison_probability_rows" and (n%4 or (support and (min(v)<0 or any(abs(sum(v[j:j+4])-1)>1e-6 for j in range(0,n,4))))):return False
            if metric=="comparison_persistence_landscape" and (n!=132 or (support and min(v)<0)):return False
            if metric=="comparison_betti" and (n!=66 or (support and min(v)<0)):return False
            if metric=="comparison_graph_diffusion" and math.isqrt(n)**2!=n:return False
            if metric=="comparison_submass" and (n!=8 or (support and (min(v)<0 or sum(v)>1+1e-6))):return False
            if metric=="comparison_anchor_matrix" and n%4:return False
            if metric=="comparison_silhouette" and (n!=66 or (support and min(v)<0)):return False
            if metric=="comparison_resistance" and (math.isqrt(n)**2!=n or (support and min(v)<-1e-8)):return False
            if metric=="comparison_heat_trace" and (n!=5 or (support and any(x<0 or x>1+1e-7 for x in v))):return False
            if support and (metric in ("comparison_psd","covmom","comparison_graph_diffusion","comparison_resistance") or (metric=="relative" and (report.kind=="tier_a_ext_class_adjusted_covariance" or op in ("principal_angles","chordal"))) or (metric=="cka" and op in ("bures","log_euclidean","affine_invariant","logdet","directed_logdet","von_neumann","shrinkage_bures"))):
                if not valid_matrix(tuple(v),metric):return False
            if support==0 and any(v):return False
            if support and metric in ("unit_l1","optional_unit_l1") and any(x<0 or x>1 for x in v):return False
            if support and metric in ("js","tv") and (min(v)<0 or sum(v)<=0):return False
            available|=support>0 and (op is None or compatible_block(op,metric,report.kind))
        if report.kind=="tier_a_ext_reference_normalized_fusion":
            tasks={}
            for name,group,n,metric,support,v in blocks(report):
                task,depth=name.rsplit(":fusion_",1);j=int(depth)
                if j not in (0,1,2) or n!=1 or metric!=("unit_l1" if j==0 else "optional_unit_l1"):return False
                tasks.setdefault(task,{})[j]=support
            for row in tasks.values():
                if set(row)!={0,1,2} or (row[2] and not row[1]) or (row[1] and not row[0]):return False
        return available
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):return False

def relative(x,y):
    norm=lambda v:math.sqrt(sum(a*a for a in v))
    den=norm(x)+norm(y)
    return norm([a-b for a,b in zip(x,y)])/den if den else 0.

def structural_absence(report):
    # A06 contains exact source/replay class counts: zero support means
    # known absence of that population. For sample-estimated neural
    # descriptors, zero support means no comparable measurement, not
    # maximal statistical discrepancy.
    return report.kind=="tier_a_distributions"

def fusion_support(a,b,mode):
    """One discrepancy unit per task, with separate information-depth overlap.

    Common-depth coverage is the mean within-task prefix overlap, not
    a global prefix count that weights deeply acquired tasks more heavily.

    A fixed-depth comparison must count tasks observed at cheaper depths
    even when neither report acquired the requested depth.
    """
    fixed={"cheap":0,"medium":1,"full":2}.get(mode)
    tasks={}
    for x,y in zip(blocks(a),blocks(b)):
        name,group,_,_,sa,_=x;sb=y[-2]
        task,depth=name.rsplit(":fusion_",1)
        tasks.setdefault(task,(group,{}))[1][int(depth)]=(sa,sb)
    totals={};depths={};compared={};prefix_union=prefix_common=0
    depth_sum=0.
    for task,(group,prefix) in tasks.items():
        if not any(sa or sb for sa,sb in prefix.values()):continue
        row=totals.setdefault(group,{"union":0,"observed_common":0,"common":0,"min_support":None})
        row["union"]+=1
        acquired=sum(bool(sa or sb) for sa,sb in prefix.values())
        prefix_union+=acquired
        shared=[j for j,(sa,sb) in prefix.items() if sa and sb]
        prefix_common+=len(shared)
        depth_sum+=len(shared)/acquired
        if shared:depths[task]=max(shared)
        chosen=fixed if fixed is not None else max(shared,default=-1)
        if chosen not in shared:continue
        compared[task]=chosen
        row["observed_common"]+=1;row["common"]+=1
        sa,sb=prefix[chosen]
        row["min_support"]=min(sa,sb) if row["min_support"] is None else min(row["min_support"],sa,sb)
    u=sum(v["union"] for v in totals.values());c=sum(v["common"] for v in totals.values())
    task_fraction=c/u if u else 0.
    depth_fraction=depth_sum/u if u else 0.
    return {"union":u,"observed_common":c,"common":c,"fraction":depth_fraction if fixed is None else task_fraction,"groups":totals,
            "fusion_task_fraction":task_fraction,"fusion_depth_fraction":depth_fraction,
            "fusion_common_depth":depths,"fusion_compared_depth":compared,"fusion_comparison":mode,
            "fusion_prefix_overlap":{"common":prefix_common,"union":prefix_union}}

def support_summary(a,b):
    """Available-coordinate coverage; not a confidence interval or divergence.

    Union excludes blocks unavailable on both sides. Structural absence is
    actual evidence for exact label counts. Estimator support counts are
    reported separately; they need not be independent sample sizes.
    """
    if a is None or b is None or a.metric!="tier_a" or b.metric!="tier_a" or not a.valid() or not b.valid() or (a.kind,a.space,a.task,a.labels)!=(b.kind,b.space,b.task,b.labels):
        return None
    layout=json.loads(a.space.split(":",1)[1]);op=layout.get("comparison")
    fusion_mode=layout["coordinate"].rsplit(":fusion_compare=",1)[-1] if ":fusion_compare=" in layout["coordinate"] else "common"
    if a.kind=="tier_a_ext_reference_normalized_fusion":return fusion_support(a,b,fusion_mode)
    from .comparison_registry import compatible_block,SUBSPACE
    from .comparators import native_distance
    totals={}
    for x,y in zip(blocks(a),blocks(b)):
        name,group,_,metric,sa,v=x;sb,w=y[-2:]
        if op and not compatible_block(op,metric,a.kind):continue
        if not sa and not sb:continue
        row=totals.setdefault(group,{"union":0,"observed_common":0,"common":0,"min_support":None})
        row["union"]+=1
        if sa and sb:row["observed_common"]+=1
        comparable=bool(sa and sb or structural_absence(a))
        # Only these operators can be undefined on otherwise valid native
        # observations. Do not solve expensive transport twice to count support.
        if sa and sb and op in (*SUBSPACE,"rank_spearman","profile_slope","frequency_weighted_l1","phase_contrast"):
            comparable=native_distance(op,name,metric,v,w,a.kind) is not None
        if comparable:
            row["common"]+=1
            if sa and sb:row["min_support"]=min(sa,sb) if row["min_support"] is None else min(row["min_support"],sa,sb)
    u=sum(v["union"] for v in totals.values());c=sum(v["common"] for v in totals.values())
    out={"union":u,"observed_common":sum(v["observed_common"] for v in totals.values()),"common":c,"fraction":c/u if u else 0.,"groups":totals}
    return out

def support_fraction(a,b):
    evidence=support_summary(a,b)
    return evidence["fraction"] if evidence is not None else 1.

def report_distance(a,b):
    # A minimum common-union coverage contract rejects predominantly
    # unobserved comparisons without inventing a statistical discrepancy.
    # Coverage itself remains separately inspectable by the controller.
    if support_fraction(a,b)<.5:return None
    if a.kind=="tier_a_ext_reference_normalized_fusion":
        # Compare the deepest jointly acquired prefix per task. Never
        # compare a cheap rank with a full-ensemble rank or double-count
        # nested prefixes. The support contract above still applies.
        coordinate=json.loads(a.space.split(":",1)[1])["coordinate"]
        mode=coordinate.rsplit(":fusion_compare=",1)[-1] if ":fusion_compare=" in coordinate else "common"
        fixed_depth={"cheap":0,"medium":1,"full":2}.get(mode)
        tasks={}
        for x,y in zip(blocks(a),blocks(b)):
            name,group,_,_,sa,v=x;sb,w=y[-2:]
            if sa and sb:
                task,depth=name.rsplit(":fusion_",1)
                if fixed_depth is not None and int(depth)!=fixed_depth:continue
                old=tasks.get(task)
                if old is None or int(depth)>old[0]:tasks[task]=(int(depth),group,abs(v[0]-w[0]))
        groups={}
        for _,group,value in tasks.values():groups.setdefault(group,[]).append(value)
        return sum(sum(v)/len(v) for v in groups.values())/len(groups) if groups else None

    layout=json.loads(a.space.split(":",1)[1])
    if layout.get("comparison"):
        from .comparators import compare_reports
        return compare_reports(a,b,layout)
    # An adaptively acquired channel is not evidence of similarity when
    # only one report observes it. Scores across different masks are unknown.
    if a.kind=="tier_a_ext_diagnostic_escalation":
        if any(bool(x[-2])!=bool(y[-2]) for x,y in zip(blocks(a),blocks(b))):return None
    groups={}
    for aa,bb in zip(blocks(a),blocks(b)):
        _,group,n,metric,sa,x=aa
        sb,y=bb[-2:]
        if not sa and not sb:continue
        if not sa or not sb:
            if not structural_absence(a) or metric=="optional_unit_l1":continue
            d=1.
        elif metric=="covmom":
            p=(math.isqrt(1+4*n)-1)//2
            cx=[x[p+i*p+j]-x[i]*x[j] for i in range(p) for j in range(p)]
            cy=[y[p+i*p+j]-y[i]*y[j] for i in range(p) for j in range(p)]
            d=(relative(x[:p],y[:p])+relative(cx,cy))/2
        elif metric=="uncertain_mean":
            # Independent-example plug-in SE with prespecified variance floor;
            # a descriptive uncertainty-adjusted score, not a p-value.
            vx=max(0.,x[1]-x[0]**2);vy=max(0.,y[1]-y[0]**2)
            z=abs(x[0]-y[0])/math.sqrt(vx/sa+vy/sb+.01)
            d=z/(1+z)
        elif metric=="relative":d=relative(x,y)
        elif metric in ("unit_l1","optional_unit_l1"):d=sum(abs(u-v) for u,v in zip(x,y))/n
        elif metric=="bounded_l2":
            z=math.sqrt(sum((u-v)**2 for u,v in zip(x,y)));d=z/(1+z)
        elif metric=="bounded_l1":
            z=sum(abs(u-v) for u,v in zip(x,y))/n;d=z/(1+z)
        elif metric=="cka":
            den=math.sqrt(sum(u*u for u in x)*sum(v*v for v in y))
            d=1-sum(u*v for u,v in zip(x,y))/den if den else float(any(x)!=any(y))
        elif metric=="tv":
            sx,sy=sum(x),sum(y);d=.5*sum(abs(u/sx-v/sy) for u,v in zip(x,y))
        elif metric=="js":
            from .statistics import js
            d=js(x,y) # equal-mass ordered probability rows => mean row JS
        else:
            k=n//2
            vx=[math.sqrt(max(0.,q-m*m)) for m,q in zip(x[:k],x[k:])]
            vy=[math.sqrt(max(0.,q-m*m)) for m,q in zip(y[:k],y[k:])]
            d=(relative(x[:k],y[:k])+relative(vx,vy))/2
        groups.setdefault(group,[]).append(max(0.,min(1.,float(d))))
    return sum(sum(v)/len(v) for v in groups.values())/len(groups) if groups else None

def pooled_report(records,template,weighted):
    if any(not r.valid() or (r.space,r.kind,r.task,r.labels,r.metric)!=(template.space,template.kind,template.task,template.labels,template.metric) for r in records):
        raise ValueError("incompatible Tier-A reports")
    result=[]
    op=json.loads(template.space.split(":",1)[1]).get("comparison")
    for group in zip(*(blocks(r) for r in records)):
        n=group[0][2]
        active=[(b[-2] if weighted else 1.,b[-1]) for b in group if b[-2]>0]
        if (template.kind=="tier_a_ext_diagnostic_escalation" or (template.kind=="tier_a_ext_reference_normalized_fusion" and group[0][0].endswith((":fusion_1",":fusion_2")))) and len(active)!=len(group):active=[]
        count=sum(w for w,_ in active)
        if count and op=="orthogonal_procrustes" and group[0][3]=="comparison_anchor_matrix":
            import numpy as np
            # Alternating generalized Procrustes approximation. Start
            # with a nonzero largest-norm representative where possible.
            matrices=[(w,np.asarray(v).reshape(4,-1)) for w,v in active]
            target=max(matrices,key=lambda p:p[0]*np.linalg.norm(p[1]))[1].copy()
            for _ in range(64):
                aligned=[]
                for w,a in matrices:
                    u,_,vt=np.linalg.svd(a.T@target,full_matrices=False)
                    aligned.append(w*(a@u@vt))
                nxt=sum(aligned)/count
                err=np.linalg.norm(nxt-target)/max(1e-12,np.linalg.norm(target))
                target=nxt
                if err<1e-8:break
            pooled=target.ravel().tolist()
        else:
            pooled=[sum(w*v[j] for w,v in active)/count for j in range(n)] if count else [0.]*n
        # A235: mean of bootstrap SDs bounds the SD of a weighted mean
        # under arbitrary dependence (Minkowski), not an estimated pooled SE.
        result.extend([float(count),*pooled])
    return replace(template,client=-1,round=max(r.round for r in records),window="pooled",
                   counts=tuple(result),sample_count=sum(r.sample_count for r in records))
