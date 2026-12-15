"""Opt-in ResNet-18/CIFAR-100 research expansion. Existing IDs are immutable."""
RESEARCH = [
  {
    "id": "A96",
    "name": "weight_distribution",
    "view": "hist",
    "source": "01;12",
    "description": "Signed weights of a deterministic bounded per-tensor sample"
  },
  {
    "id": "A97",
    "name": "weight_spectrum",
    "view": "hist",
    "source": "02;12",
    "description": "Singular spectrum of a fixed sampled filter-row matrix, normalized by sqrt(input dimension)"
  },
  {
    "id": "A98",
    "name": "filter_coherence",
    "view": "hist",
    "source": "12",
    "description": "Off-diagonal signed cosine similarities of sampled convolution filters"
  },
  {
    "id": "A99",
    "name": "reference_weight_displacement",
    "view": "vector",
    "source": "12;21",
    "description": "Magnitude and direction of displacement from the frozen post-bootstrap reference"
  },
  {
    "id": "A100",
    "name": "population_activity",
    "view": "hist",
    "source": "03;20",
    "description": "Per-image fraction of positive final-stage channels"
  },
  {
    "id": "A101",
    "name": "class_selectivity",
    "view": "vector",
    "source": "13;33",
    "description": "Class-conditioned channel response relative to other observed classes"
  },
  {
    "id": "A102",
    "name": "relu_hurdle",
    "view": "hurdle",
    "source": "03;52;76",
    "description": "Exact zero fraction and conditional positive activation distribution"
  },
  {
    "id": "A103",
    "name": "true_class_margin",
    "view": "hist",
    "source": "08;17",
    "description": "True-class logit minus strongest competing logit"
  },
  {
    "id": "A104",
    "name": "directional_gradient_concentration",
    "view": "vector",
    "source": "04;71",
    "description": "Equal-weight normalized projected-head-gradient resultant"
  },
  {
    "id": "A105",
    "name": "gradient_noise_ratio",
    "view": "vector",
    "source": "04;70",
    "description": "Projected-head-gradient noise-to-signal ratio and both energy components"
  },
  {
    "id": "A106",
    "name": "kernel_target_alignment",
    "view": "vector",
    "source": "07;24",
    "description": "Centered feature Gram alignment with one-hot label Gram"
  },
  {
    "id": "A107",
    "name": "neighborhood_purity",
    "view": "hist",
    "source": "07;65",
    "description": "Leave-one-out nearest-neighbor label agreement per image"
  },
  {
    "id": "A108",
    "name": "twonn_geometry",
    "view": "hist",
    "source": "07;88",
    "description": "Local TwoNN log-radius ratio distribution; reciprocal pooled mean is a separate estimator"
  },
  {
    "id": "A109",
    "name": "spatial_autocorrelation",
    "view": "hist",
    "source": "36;65",
    "description": "Per-image stage-1 Moran I under a four-neighbor spatial graph"
  },
  {
    "id": "A110",
    "name": "brightness_response",
    "view": "vector",
    "source": "36;42",
    "description": "Paired loss and probability-displacement curves under bounded additive brightness perturbations"
  },
  {
    "id": "A111",
    "name": "anchor_forgetting_events",
    "view": "vector",
    "source": "09;14;33",
    "description": "Cumulative correct-to-incorrect transitions on fixed labelled public probes"
  },
  {
    "id": "A112",
    "name": "anchor_retention",
    "view": "vector",
    "source": "09;33",
    "description": "Current accuracy, best prior accuracy, and observed forgetting gap on fixed public probes"
  },
  {
    "id": "A113",
    "name": "virtual_plasticity_retention",
    "view": "vector",
    "source": "33;64",
    "description": "Disjoint current-data virtual SGD step and current/historical loss changes"
  }
]
RESEARCH_NAMES = tuple(x["name"] for x in RESEARCH)
RESEARCH_KINDS = tuple("tier_a_ext_"+name for name in RESEARCH_NAMES)
# Histograms are one normalized row per block. No TV variant: default is TV.
HIST_RESEARCH_OPS = ("kl","reverse_kl","jeffreys","js","hellinger","triangular","renyi","ks","cvm","anderson_darling","w1","w2","energy")
# Signed vectors retain magnitude; angular is not universally informative.
VECTOR_RESEARCH_OPS = ("canberra","bray_curtis")
def research_operators(i):
    if not 96 <= i < 96+len(RESEARCH):
        return ()
    entry=RESEARCH[i-96]
    if entry["view"]=="hist":
        return HIST_RESEARCH_OPS
    if entry["view"]=="hurdle":
        return ()  # dedicated zero-mass plus conditional-positive default
    # Scalar alignment/concentration: alternate normalized scalar distances duplicate default.
    if entry["name"] in ("directional_gradient_concentration","kernel_target_alignment"):
        return ()
    return VECTOR_RESEARCH_OPS
