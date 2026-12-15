"""Prespecified economical research matrix; no Cartesian expansion at runtime.

Select complete dependency closures from the existing, fixed-backbone catalog.
Retain exact source configurations and matched baselines; never tune on results.
"""
CORE_TASK_IL_IDS=(
    "E01-01","E01-03","E01-05","E01-07",
    "E02-01","E02-03",
    "E03-02","E03-06",
    "E04-02",
    "E05-01","E05-03","E05-05","E05-07",
    "E06-02",
    "E07-01","E07-05",
    "E08-01","E08-03",
    "E09-01","E09-05",
    "E10-01","E10-03",
)

CORE_FAMILY_COUNT=95
CORE_SIGNAL_COUNT=3*CORE_FAMILY_COUNT
SCREEN_COUNT=CORE_SIGNAL_COUNT+2
COMPACT_PRIMARY_COUNT=SCREEN_COUNT+73
COMPACT_TRAIN_COUNT=COMPACT_PRIMARY_COUNT+22
COMPACT_JOB_COUNT=COMPACT_TRAIN_COUNT+56
EXHAUSTIVE_SELECTOR_COUNT=7*CORE_FAMILY_COUNT
EXHAUSTIVE_TRAIN_COUNT=360+1440*EXHAUSTIVE_SELECTOR_COUNT
PUBLIC_PROBE_PER_CLASS=4
CORE_REGIME='controlled_dynamic'
CORE_RUNTIME_FLAGS=('--sync-windowed','--sync-controlled-stream','--sync-audit-references','--sync-counterfactual','--sync-charge-control','--sync-bandwidth-audit')
def read_core_signal_entries(include_hybrids=False,include_research=False):
    import json
    from pathlib import Path
    rows=[json.loads(line) for line in (Path(__file__).resolve().parents[1]/"configs/sync/core_signal_ledger.jsonl").read_text().splitlines() if line.strip()]
    signals={"activation_distribution":("tier_a_features",[]),
             "functional_predictions":("tier_a_functional",[]),
             "replay_loss_forgetting":("tier_a_replay_loss",[]),
             "gradient_interference":("tier_a_interference",["--sync-native-space"]),
             "class_conditional_prototypes":("tier_a_prototypes",[]),
             "current_historical_js":("tier_a_distributions",[]),
             "model_update_similarity":("tier_a_cached_update",["--sync-native-space"]),
             "replay_aware_gradients":("tier_a_gradients",["--sync-native-space"])}
    expansion=["virtual_transfer","gradient_covariance","conditional_gradients","joint_observables","kernel_mmd","loss_tails","fisher_structure","activation_gram","sliced_wasserstein","support_coverage","gradient_subspace","gradient_curvature","confusion","decision_geometry","gradient_cancellation","cluster_geometry","replay_age","preactivation","batchnorm_shift","anchor_similarity","robust_quantiles","perturbation","residual_paths","coactivation","temporal_trajectory"]
    native=["virtual_transfer","gradient_covariance","conditional_gradients","joint_observables","fisher_structure","gradient_subspace","gradient_curvature","gradient_cancellation"]
    expansion += ["layer_error","preactivation_joint","synaptic_contributions","relu_boundaries","gradient_propagation","gradient_activation","layer_parameter_gradients","normalization_transform","conditional_preactivation","neuron_divergence","synaptic_utilization","spatial_features","cross_layer_transform","gradient_weight","gradient_sparsity","activation_spectrum","activation_patterns","input_sensitivity","spatial_gram","pooling_response","spatial_frequency","cross_layer_similarity"]
    native += ["layer_error","preactivation_joint","gradient_propagation","gradient_activation","layer_parameter_gradients","gradient_weight","gradient_sparsity","input_sensitivity"]
    expansion += ["model_data_decomposition","raw_input","conditional_raw_input","pca_residual","reference_knn","joint_mmd","loss_conditioned_gradient","paired_error_disagreement","bidirectional_transfer","calibration_errors","gradient_loss_tail","model_fisher","raw_spatial","robust_shape","energy_concentration","neural_information","hsic","distance_correlation","copula","cross_cumulants","higher_information","reference_density","density_ratio","mixture_occupancy","density_conditioned_loss","output_covariance","boundary_sensitivity","internal_intervention","hessian_spectrum","jacobian_spectrum","gauss_newton","neural_tangent","natural_gradient","learning_rate_response","neural_collapse","precision_structure","activation_graph","temporal_dependence","drift_path","input_attribution"]
    native += ["joint_mmd","loss_conditioned_gradient","gradient_loss_tail","model_fisher","neural_information","hsic","distance_correlation","copula","cross_cumulants","higher_information","boundary_sensitivity","hessian_spectrum","jacobian_spectrum","gauss_newton","neural_tangent","natural_gradient","learning_rate_response","bidirectional_transfer","input_attribution"]
    for name in expansion:
        kind="tier_a_ext_"+name
        signals[name]=(kind,["--sync-native-space"] if name in native else [])
    methods={"M1":"own","M2":"server","M3":"peer"}
    mechanism_flags={"M1":["--sync-local-reference","last_sync"],"M2":["--sync-bank-reference","aggregate"],"M3":["--sync-peer-transport","central"]}
    if len(rows)!=CORE_SIGNAL_COUNT or len({x["id"] for x in rows})!=CORE_SIGNAL_COUNT or {(x["signal"],x["method"]) for x in rows}!={(s,m) for s in signals for m in methods}:
        raise ValueError("core requires exactly 95 high-priority signal families crossed with three mechanisms")
    for x in rows:
        extractor,options=signals[x["signal"]]
        if x["flags"]!=["--sync-signal",extractor,*options,*mechanism_flags[x["method"]]]:
            raise ValueError("core signal or mechanism flags differ from fixed contract")
        if x["policy"]!=methods[x["method"]] or (x["regime"],x["seed"],x["k"])!=(CORE_REGIME,42,3):
            raise ValueError("core matrix changes a fixed condition")
    if include_research:
        from flcore.sync.research_registry import RESEARCH
        for entry in RESEARCH:
            name=entry["name"];extractor="tier_a_ext_"+name
            signals[name]=(extractor,[])
            for method,policy in methods.items():
                rows.append({"id":entry["id"]+"-"+method,"signal":name,"method":method,
                             "policy":policy,"regime":CORE_REGIME,"seed":42,"k":3,
                             "flags":["--sync-signal",extractor,*mechanism_flags[method]]})
    if include_hybrids:
        hybrid_flags={"M12":["combined12","--sync-local-reference","last_sync","--sync-bank-reference","aggregate"],"M13":["combined13","--sync-local-reference","last_sync","--sync-peer-transport","central"],"M23":["combined23","--sync-bank-reference","aggregate","--sync-peer-transport","central"],"M123":["combined123","--sync-local-reference","last_sync","--sync-bank-reference","aggregate","--sync-peer-transport","central"]}
        for row in tuple(rows):
            if row["method"]!="M1":continue
            extractor,options=signals[row["signal"]]
            for method,(policy,*flags) in hybrid_flags.items():
                rows.append({**row,"id":row["id"].split("-")[0]+"-"+method,"method":method,
                             "policy":policy,"flags":["--sync-signal",extractor,*options,*flags]})
    return rows
