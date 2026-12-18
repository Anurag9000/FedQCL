"""Prespecified fixed-budget methodology screen with typed discrepancy interactions."""
from functools import lru_cache
SELECTED_SIGNALS={"activation_distribution","replay_loss_forgetting","current_historical_js","replay_aware_gradients","decision_geometry","model_data_decomposition","true_class_margin","anchor_retention"}
FILTERS=("ewma","cusum","velocity","bocpd","eprocess")
OBJECTIVES=("minimax","rms")
@lru_cache(maxsize=1)
def variants():
    from core_suite import read_core_signal_entries
    rows=read_core_signal_entries(include_research=True)
    output=[]
    for x in rows:
        if x["signal"] not in SELECTED_SIGNALS:continue
        if x["method"] in ("M1","M2"):
            for j,method in enumerate(FILTERS,1):
                output.append((f"D{j:02d}-"+x["id"],x["signal"],x["method"],x["policy"],
                    [*x["flags"],"--sync-score-filter",method]))
        elif x["method"]=="M3":
            for j,method in enumerate(OBJECTIVES,1):
                output.append((f"U{j:02d}-"+x["id"],x["signal"],x["method"],x["policy"],
                    [*x["flags"],"--sync-peer-objective",method]))
    if len(output)!=len(SELECTED_SIGNALS)*(2*len(FILTERS)+len(OBJECTIVES)):
        raise ValueError("methodology inventory mismatch")
    # Resolution changes are applied only to actual quantile views. Probe
    # count variants use observed local examples; the minimum is <= the cap.
    for x in rows:
        family=x["id"].split("-")[0]
        if family in ("A96","A97","A100","A103","A108","A109","A115","A117"):
            for j,n in enumerate((11,41),1):
                output.append((f"R{j:02d}-"+x["id"]+"~quantile_w1",x["signal"],x["method"],x["policy"],
                    [*x["flags"],"--sync-comparison","quantile_w1","--sync-comparison-view","native","--sync-research-quantiles",str(n)]))
        if family in ("A100","A101","A103","A106","A107","A109","A118","A133"):
            for j,n in enumerate((32,64),3):
                output.append((f"R{j:02d}-"+x["id"],x["signal"],x["method"],x["policy"],
                    [*x["flags"],"--sync-observation-size",str(n)]))
        if family in ("A101","A102","A104","A105"):
            for j,n in enumerate((4,8),5):
                output.append((f"R{j:02d}-"+x["id"],x["signal"],x["method"],x["policy"],
                    [*x["flags"],"--sync-sketch-dim",str(n)]))
        if x["method"]=="M3":
            objectives=[]
            if family in ("A02","A06","A10","A21"):objectives.append(("U03","centroid_match"))
            if family in ("A03","A05","A64","A112"):objectives.append(("U04","worst_task"))
            if family=="A02":objectives.extend((("U05","ensemble_balanced"),("U06","ensemble_retention")))
            for ident,method in objectives:
                output.append((ident+"-"+x["id"],x["signal"],x["method"],x["policy"],
                    [*x["flags"],"--sync-peer-objective",method]))
        if x["method"]=="M2" and family in ("A06","A21"):
            output.append(("U07-"+x["id"],x["signal"],x["method"],x["policy"],
                [*x["flags"],"--sync-research-center","aitchison"]))
        # Targeted scalar sequential ranking filters, not significance claims.
        if x["method"] in ("M1","M2") and family in ("A01","A03","A06","A103"):
            for j,mode in enumerate(["page_hinkley","mosum","adwin","kswin","shiryaev_roberts","glr","variance_scan","edetector"],6):
                output.append((f"D{j:02d}-"+x["id"],x["signal"],x["method"],x["policy"],
                    [*x["flags"],"--sync-score-filter",mode]))
        if x["method"]=="M1" and family in ("A06","A103","A164"):
            from flcore.sync.shift_references import MODES
            for j,mode in enumerate(MODES[1:],9):
                output.append((f"R{j:02d}-"+x["id"],x["signal"],x["method"],x["policy"],
                    [*x["flags"],"--sync-shift-reference",mode]))
        if x["method"]=="M3" and family in ("A06","A103","A164"):
            from flcore.sync.shift_peer import MODES
            for j,mode in enumerate(MODES[1:],8):
                output.append((f"U{j:02d}-"+x["id"],x["signal"],x["method"],x["policy"],
                    [*x["flags"],"--sync-shift-peer",mode]))
        if x["method"]=="M1" and family in ("A06","A103","A164","A165"):
            for j,(ref,mode) in enumerate(((ref,mode) for ref in ("fixed","dual") for mode in ("ewma","cusum","bocpd")),14):
                output.append((f"D{j:02d}-"+x["id"],x["signal"],x["method"],x["policy"],[*x["flags"],"--sync-shift-reference",ref,"--sync-score-filter",mode]))
        if x["method"]=="M1" and family in ("A06","A103","A164","A165"):
            for j,mode in enumerate(("mewma","mcusum","kernel_scan"),20):
                output.append((f"D{j:02d}-"+x["id"],x["signal"],x["method"],x["policy"],[*x["flags"],"--sync-shift-reference","fixed","--sync-shift-multivariate",mode]))
        if x["method"]=="M1" and family in ("A06","A103","A164","A165"):
            for j,mode in enumerate(("hotelling","covariance_scan","multiscale_kernel_scan","innovation","graph_scan"),23):
                output.append((f"D{j:02d}-"+x["id"],x["signal"],x["method"],x["policy"],[*x["flags"],"--sync-shift-reference","fixed","--sync-shift-multivariate",mode]))
            output.append(("D28-"+x["id"],x["signal"],x["method"],x["policy"],[*x["flags"],"--sync-shift-reference","fixed","--sync-score-filter","conformal_power"]))
        if family in ("A164","A165","A166","A176","A178","A181","A183","A184","A186","A187"):
            for j,n in enumerate((16,64),23):
                output.append((f"R{j:02d}-"+x["id"],x["signal"],x["method"],x["policy"],[*x["flags"],"--sync-observation-size",str(n),"--sync-min-observation",str(min(32,n))]))
        if family=="A187":
            for j,mode in enumerate(("cheap","medium","full","random"),17):
                output.append((f"R{j:02d}-"+x["id"],x["signal"],x["method"],x["policy"],[*x["flags"],"--sync-shift-acquisition",mode]))
            for j,mode in enumerate(("max","top2"),21):
                output.append((f"R{j:02d}-"+x["id"],x["signal"],x["method"],x["policy"],[*x["flags"],"--sync-shift-fusion",mode]))
            for j,flag,mode in ((25,"--sync-shift-acquisition","cost_gain"),(26,"--sync-shift-fusion","redundancy"),(27,"--sync-shift-fusion","rank_mean")):
                output.append((f"R{j:02d}-"+x["id"],x["signal"],x["method"],x["policy"],[*x["flags"],flag,mode]))
        if family=="A255":
            for j,flag,mode in ((28,"--sync-monitor-mode","label_free"),(29,"--sync-monitor-mode","delayed"),(30,"--sync-label-delay","0"),(31,"--sync-label-delay","4")):
                output.append((f"R{j:02d}-"+x["id"],x["signal"],x["method"],x["policy"],[*x["flags"],flag,mode]))
        if family=="A256":
            for j,mode in ((32,"short"),(33,"long")):
                output.append((f"R{j:02d}-"+x["id"],x["signal"],x["method"],x["policy"],[*x["flags"],"--sync-monitor-window",mode]))
        if family=="A257":
            for j,mode in ((34,"cheap"),(35,"full")):
                output.append((f"R{j:02d}-"+x["id"],x["signal"],x["method"],x["policy"],[*x["flags"],"--sync-diagnostic-escalation",mode]))
        if family in ("A96","A100","A103"):
            for j,mode in ((36,"compact16"),(37,"compact32")):
                output.append((f"R{j:02d}-"+x["id"]+"~quantile_w1",x["signal"],x["method"],x["policy"],[*x["flags"],"--sync-comparison","quantile_w1","--sync-comparison-view","native","--sync-research-quantile-estimator",mode]))
        if family=="A141":
            for j,mode in enumerate(("low","high"),7):
                output.append((f"R{j:02d}-"+x["id"],x["signal"],x["method"],x["policy"],
                    [*x["flags"],"--sync-research-acquisition",mode]))
    # Rank/coverage objectives accept every bounded typed comparator. More
    # assumption-sensitive sequential filters retain their declared signal
    # pilots but now cross their compatible explicit discrepancies.
    from flcore.sync.comparison_registry import comparison_entries
    seen={v[0] for v in output}
    def add(ident,x,flags):
        key=ident+"-"+x["id"]
        if key not in seen:
            output.append((key,x["signal"],x["method"],x["policy"],[*x["flags"],*flags]));seen.add(key)
    for x in [*rows,*comparison_entries(rows)]:
        family=x["id"].split("-")[0];method=x["method"];op=x.get("comparison","default")
        if method in ("M1","M2"):
            for j,mode in enumerate(FILTERS[:3],1):
                add(f"D{j:02d}",x,["--sync-score-filter",mode])
            if x["signal"] in SELECTED_SIGNALS:
                for j,mode in enumerate(FILTERS[3:],4):
                    add(f"D{j:02d}",x,["--sync-score-filter",mode])
            if family in ("A01","A03","A06","A103"):
                for j,mode in enumerate(("page_hinkley","mosum","adwin","kswin","shiryaev_roberts","glr","variance_scan","edetector"),6):
                    add(f"D{j:02d}",x,["--sync-score-filter",mode])
        else:
            for j,mode in enumerate(OBJECTIVES,1):
                add(f"U{j:02d}",x,["--sync-peer-objective",mode])
        if method=="M1" and family in ("A06","A103","A164","A165"):
            for j,(ref,mode) in enumerate(((ref,mode) for ref in ("fixed","dual") for mode in ("ewma","cusum","bocpd")),14):
                add(f"D{j:02d}",x,["--sync-shift-reference",ref,"--sync-score-filter",mode])
            add("D28",x,["--sync-shift-reference","fixed","--sync-score-filter","conformal_power"])
        if method=="M1" and family in ("A06","A103","A164"):
            from flcore.sync.shift_references import MODES
            for j,mode in enumerate(MODES[1:],9):
                add(f"R{j:02d}",x,["--sync-shift-reference",mode])
        if method=="M2":
            from flcore.sync.geometry_reference import supports_geometry_index
            if supports_geometry_index(int(family[1:]),op):add("U11",x,["--sync-research-center","geometry"])
        i=int(family[1:])
        if method=="M3":
            from flcore.sync.research_coalition import supports_centroid_index,supports_worst_task_index
            if supports_centroid_index(i,op):add("U03",x,["--sync-peer-objective","centroid_match"])
            if supports_worst_task_index(i,op):add("U04",x,["--sync-peer-objective","worst_task"])
            from flcore.sync.shift_peer import SUPPORTED_IDS,MODES as PEER_MODES
            if i in SUPPORTED_IDS:
                for j,mode in enumerate(PEER_MODES[1:],8):add(f"U{j:02d}",x,["--sync-shift-peer",mode])
        if method=="M2" and op=="default" and i in (79,251):add("U07",x,["--sync-research-center","aitchison"])
        if method=="M3":
            from flcore.sync.research_coalition import MULTIWAY_OBJECTIVES,supports_multiway
            from flcore.sync.comparison_registry import ORIGINAL_KINDS
            from flcore.sync.expanded_registry import ALL_KINDS
            if supports_multiway((*ORIGINAL_KINDS,*ALL_KINDS)[i-1],op):
                for j,objective in enumerate(MULTIWAY_OBJECTIVES,12):add(f"U{j:02d}",x,["--sync-peer-objective",objective])
        # Qualified descriptive warm-up panel; stable references prevent
        # selection-induced M1 resets from erasing the three-point fit.
        if method in ("M1","M2") and family in ("A01","A02","A06","A10","A14","A17","A21","A26","A33","A50","A58","A74","A85","A96","A102","A103","A159","A175","A181","A200","A232","A251",):
            modes=(*FILTERS,"page_hinkley","mosum","adwin","kswin","shiryaev_roberts","glr","variance_scan","edetector")
            extra=["--sync-shift-reference","fixed"] if method=="M1" else []
            for j,mode in enumerate(modes,29):
                add(f"D{j:02d}",x,[*extra,"--sync-score-filter",mode,"--sync-score-calibration","warmup"])
            if method=="M1":add("D42",x,[*extra,"--sync-score-filter","conformal_power","--sync-score-calibration","warmup"])
        if method=="M1" and op=="default" and family in ("A166","A167","A168","A169","A170","A171","A172","A177","A178","A179","A180","A182","A183","A184","A185","A186","A230","A231","A256",):
            from flcore.sync.shift_multivariate import MODES as MV
            for j,mode in enumerate(MV[1:],20):add(f"D{j:02d}",x,["--sync-shift-reference","fixed","--sync-shift-multivariate",mode])
        if method=="M1" and op=="default":
            from flcore.sync.shift_multivariate import SUPPORTED_KINDS,MODES as MV
            if x["flags"][1] in SUPPORTED_KINDS:
                for j,mode in enumerate(MV[1:]):
                    add(f"D{20+j:02d}",x,["--sync-shift-reference","fixed","--sync-shift-multivariate",mode])
                    add(f"D{43+j:02d}",x,["--sync-shift-reference","fixed","--sync-shift-multivariate",mode,"--sync-shift-vector","signed"])
        if method=="M1" and family in ("A01","A14","A21","A74","A96","A159","A200","A232",):
            from flcore.sync.shift_references import MODES
            for j,mode in enumerate(MODES[1:],9):add(f"R{j:02d}",x,["--sync-shift-reference",mode])
        if op=="default" and family in ("A10","A11","A12","A14","A19","A21","A57","A58","A74","A159","A173","A174","A175","A200","A232","A235","A237","A251",):
            for j,n in enumerate((32,64),3):add(f"R{j:02d}",x,["--sync-observation-size",str(n),"--sync-min-observation",str(min(32,n))])
        if op=="default" and family in ("A01","A08","A10","A12","A15","A16","A19","A35","A67","A159","A200","A232","A237",):
            for j,n in enumerate((2,4) if family in ("A10","A15","A16","A35","A67") else (4,8),5):add(f"R{j:02d}",x,["--sync-sketch-dim",str(n)])
        if op in ("quantile_w1","quantile_w2","upper_tail_quantile","lower_tail_quantile") and family in ("A96","A98","A100","A103","A107","A108","A109","A115","A116","A117","A134",):
            for j,mode in ((36,"compact16"),(37,"compact32")):add(f"R{j:02d}",x,["--sync-research-quantile-estimator",mode])
        i=int(family[1:])
        if method=="M1" and (i in (2,8,10,11,12,15,16,17,18,22,26,29,35,50,57,58,59,60,69,79,81,84,85,91,97,98,100,107,108,109,115,116,117,134,169,170,171,172,173,174,175,181,184,192,200,212,220,230,231,237,239,250,251,166,167,168,179,180,182,183,185,186,49,62,65,80,140,226,189,196,215,221,222,227,240,241,) or (op!="default" and i in (128,150,153,155,156,163,164,165,176,193,195,198,204,214,217,228,234,242,252,253,))):
            from flcore.sync.shift_references import MODES
            for j,mode in enumerate(MODES[1:],9):add(f"R{j:02d}",x,["--sync-shift-reference",mode])
        if op!="default" and i in (10,11,12,14,19,21,57,58,74,159,173,174,175,200,232,235,237,251,100,101,103,106,107,109,118,133,):
            for j,n in enumerate((32,64),3):add(f"R{j:02d}",x,["--sync-observation-size",str(n),"--sync-min-observation",str(min(32,n))])
        if op!="default" and i in (1,8,10,12,15,16,19,35,67,159,200,232,237,):
            for j,n in enumerate((2,4) if i in (10,15,16,35,67) else (4,8),5):add(f"R{j:02d}",x,["--sync-sketch-dim",str(n)])
        if op!="default" and i in (164,165,166,176,178,181,183,184,186,187,):
            for j,n in enumerate((16,64),23):add(f"R{j:02d}",x,["--sync-observation-size",str(n),"--sync-min-observation",str(min(32,n))])
        if family=="A187" and op=="default":
            for j,mode in enumerate(("cheap","medium","full"),38):add(f"R{j:02d}",x,["--sync-fusion-compare",mode])
        if op!="default" and i in (101,102,105):
            for j,n in enumerate((4,8),5):add(f"R{j:02d}",x,["--sync-sketch-dim",str(n)])
        if op in ("hurdle_quantile_w1","hurdle_quantile_w2"):
            for j,mode in ((36,"compact16"),(37,"compact32")):add(f"R{j:02d}",x,["--sync-research-quantile-estimator",mode])
        if op in ("quantile_w1","quantile_w2","upper_tail_quantile","lower_tail_quantile","hurdle_quantile_w1","hurdle_quantile_w2"):
            for j,n in enumerate((11,41),1):
                add(f"R{j:02d}",x,["--sync-research-quantiles",str(n)])
        # Explicitly qualified effective controls, excluding fixed public
        # anchors, single-example Jacobian probes and nonbinding dimensions.
        if i in (29,49,62,65,80,222,140,167,168,179,182,185,189,196,221,227,):
            for j,n in enumerate((8,16) if i in (29,49,62,65,80,222,) else (32,64),3):
                add(f"R{j:02d}",x,["--sync-observation-size",str(n),"--sync-min-observation",str(min(32,n))])
        if i in (29,49,50,62,80,166,182,183,186,189,227,):
            for j,n in enumerate((4,6) if i in (29,49,50,62,80,) else (4,8),5):
                add(f"R{j:02d}",x,["--sync-sketch-dim",str(n)])
        if i in (166,182,183,195,226,) and op in ("quantile_w1","quantile_w2","upper_tail_quantile","lower_tail_quantile"):
            for j,mode in ((36,"compact16"),(37,"compact32")):add(f"R{j:02d}",x,["--sync-research-quantile-estimator",mode])
        if method=="M1":
            from flcore.sync.shift_multivariate import TYPED_VIEWS,MODES as MV,SUPPORT_AWARE_VIEWS
            if op in SUPPORT_AWARE_VIEWS.get(i,()):
                for j,mode in enumerate(("mewma","kernel_scan"),57):
                    add(f"D{j:02d}",x,["--sync-shift-reference","fixed","--sync-shift-multivariate",mode,"--sync-shift-vector","signed","--sync-shift-projection","support_aware"])
            if op in TYPED_VIEWS.get(i,()):
                for j,mode in enumerate(MV[1:]):
                    extra=["--sync-shift-reference","fixed","--sync-shift-multivariate",mode]
                    add(f"D{20+j:02d}",x,extra)
                    add(f"D{43+j:02d}",x,[*extra,"--sync-shift-vector","signed"])
                for j,mode in enumerate(("mewma","mcusum","hotelling","innovation"),51):
                    add(f"D{j:02d}",x,["--sync-shift-reference","fixed","--sync-shift-multivariate",mode,"--sync-shift-vector","signed","--sync-shift-fit-rounds","5"])
            if (i==2 and op=="default") or (i in (74,153,176,195,242) and op in TYPED_VIEWS.get(i,())):
                for j,mode in enumerate(("mewma","kernel_scan"),55):
                    add(f"D{j:02d}",x,["--sync-shift-reference","fixed","--sync-shift-multivariate",mode,"--sync-shift-vector","signed","--sync-shift-projection","legacy8"])
    # Complete eligible scalar-filter crossings. Adaptive fusion and
    # escalation have changing information sets; keep their existing
    # descriptive short filters rather than multiply unqualified tests.
    from flcore.sync.sequential import screening_horizon_ok
    for x in [*rows,*comparison_entries(rows)]:
        i=int(x["id"].split("-")[0][1:]);method=x["method"];op=x.get("comparison","default")
        if method not in ("M1","M2") or i in (187,257):continue
        modes=(*FILTERS,"page_hinkley","mosum","adwin","kswin","shiryaev_roberts","glr","variance_scan","edetector")
        for j,mode in enumerate(modes,1):
            if screening_horizon_ok(i,op,mode):add(f"D{j:02d}",x,["--sync-score-filter",mode])
        extra=["--sync-shift-reference","fixed"] if method=="M1" else []
        for j,mode in enumerate(modes,29):
            if screening_horizon_ok(i,op,mode,True):add(f"D{j:02d}",x,[*extra,"--sync-score-filter",mode,"--sync-score-calibration","warmup"])
        if method=="M1":
            for j,(reference,mode) in enumerate(((reference,mode) for reference in ("fixed","dual") for mode in ("ewma","cusum","bocpd")),14):
                if screening_horizon_ok(i,op,mode):add(f"D{j:02d}",x,["--sync-shift-reference",reference,"--sync-score-filter",mode])
            if screening_horizon_ok(i,op,"conformal_power"):add("D28",x,["--sync-shift-reference","fixed","--sync-score-filter","conformal_power"])
            if screening_horizon_ok(i,op,"conformal_power",True):add("D42",x,["--sync-shift-reference","fixed","--sync-score-filter","conformal_power","--sync-score-calibration","warmup"])
    # The bounded Hoeffding split cannot fire in ten rounds (even before
    # warm-up or reference resets). Preserve historical filter implementation,
    # but do not schedule D08/D36 in this fixed-horizon screen.
    def informative(v):
        ident,_,_,_,flags=v
        if "--sync-score-filter" not in flags:return True
        mode=flags[flags.index("--sync-score-filter")+1]
        i=int(ident.split("-")[1][1:])
        op=flags[flags.index("--sync-comparison")+1] if "--sync-comparison" in flags else "default"
        return screening_horizon_ok(i,op,mode,"--sync-score-calibration" in flags)
    def effective_resolution(v):
        ident,signal,method,policy,flags=v
        i=int(ident.split("-")[1][1:])
        # Distinct private estimator sizes below the internal extractor cap.
        # These are the requested sample counts, not guaranteed realized support.
        if ident.startswith(("R03-","R04-")) and i in (10,57,58,74):
            n=(4,6) if i==10 else (8,16)
            cap=str(n[ident.startswith("R04-")]);flags=list(flags)
            flags[flags.index("--sync-observation-size")+1]=cap
            if "--sync-min-observation" in flags:flags[flags.index("--sync-min-observation")+1]=cap
            else:flags.extend(("--sync-min-observation",cap))
        return ident,signal,method,policy,flags
    return [effective_resolution(v) for v in output if informative(v)]

@lru_cache(maxsize=1)
def _base_index():
    from core_suite import read_core_signal_entries
    return {r["id"]:r for r in read_core_signal_entries(True,include_research=True)}

@lru_cache(maxsize=1)
def _method_index():
    return {ident:{"id":ident,"signal":signal,"method":method,"policy":policy,"flags":flags} for ident,signal,method,policy,flags in variants()}

def resolve_selector(selector):
    """Resolve canonical names and legacy aliases for executable selectors."""
    from flcore.sync.comparison_registry import lookup_comparison_entry
    from selector_naming import canonical_selector_name
    rows=_base_index()
    if selector in rows:return rows[selector]
    if "~" in selector and selector.startswith("A"):
        base=rows.get(selector.partition("~")[0])
        return lookup_comparison_entry(selector,[base]) if base else None
    methods=_method_index()
    if selector in methods:return methods[selector]
    for row in (*rows.values(),*methods.values()):
        if canonical_selector_name(row["id"],row["signal"],row["method"],row["policy"],row["flags"])==selector:
            return row
    return None
