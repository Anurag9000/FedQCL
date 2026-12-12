# Paired comparisons and validation-based profile analysis

This report recalculates prespecified design comparisons from the 509-job verified snapshot. It is a retrospective reproducibility aid, not the campaign’s still-blocked official `utility-analysis` output. Every individual pair is in `FedQCL_Utility_Paired_Comparisons.csv`; summaries use the paired difference, with sample SD and range in `FedQCL_Utility_Paired_Comparison_Summary.csv`. Accuracy is a fraction in CSV. Test-set deltas are descriptive and were not used for selection.

## Pairing rules

Pairs preserve setting and seed. Development selector comparisons hold the fixed-count schedule constant at k=3; full participation changes k and is descriptive. Budget comparisons preserve the prospective byte-ceiling setting, not necessarily realized bytes. The matched-count control replays a selected method’s participant-count schedule but randomizes client identities, so examples and bytes may differ. Fresh/stale and delta comparisons change the corresponding protocol factor as labeled. Signal/utility ablations use the matched setting and seed against their declared baseline, but each cell has one trajectory.

## Seed-42 validation profile ranking

The executed source ranking sorts 12 candidate labels (11 non-default profiles plus the existing `server` default) by descending mean **validation-accuracy gain versus random** across S04 and S14 at seed 42, then ascending mean forgetting, then profile name. The `default` label maps to the existing `server` condition; it is not a separate training run. Test metrics do not enter this ranking.

| Development rank | Profile | Mean validation gain vs random (percentage points) | Mean forgetting | S04 validation gain (pp) | S14 validation gain (pp) |
|---:|---|---:|---:|---:|---:|
| 1 | `rmp-proxy` | +1.570 | 3.425% | +0.660 | +2.480 |
| 2 | `rmp-proxy-strict` | +1.570 | 3.425% | +0.660 | +2.480 |
| 3 | `retention` | +1.350 | 3.913% | +0.880 | +1.820 |
| 4 | `rmp-full` | +1.350 | 3.913% | +0.880 | +1.820 |
| 5 | `default` | +1.030 | 3.575% | +1.120 | +0.940 |
| 6 | `acquisition` | +1.020 | 4.237% | +0.880 | +1.160 |
| 7 | `fair` | +1.020 | 4.237% | +0.880 | +1.160 |
| 8 | `rmp-retention` | +1.020 | 4.237% | +0.880 | +1.160 |
| 9 | `joint-tuned` | +1.000 | 4.412% | -0.120 | +2.120 |
| 10 | `geometry` | +0.870 | 4.725% | -0.120 | +1.860 |
| 11 | `rmp-half` | +0.820 | 4.462% | +0.240 | +1.400 |
| 12 | `rmp-proxy-broad` | +0.710 | 4.375% | +0.320 | +1.100 |

The winning profile under this exact rule is **rmp-proxy**. This is a two-setting, seed-42 validation result. It does not prove the profile is globally best. Seed 43/44 values in `tuning-confirmation` are independent confirmation cells; report them as such and do not re-rank on held-out test.

## Pairwise result inventory

| Comparison | n pairs | Mean validation delta (pp) | Mean test delta (pp, descriptive) | Mean forgetting delta (pp) | Mean total-byte delta (GB) |
|---|---:|---:|---:|---:|---:|
| `delta_vs_fresh` | 2 | -3.420 | -3.635 | +1.763 | +0.0000 |
| `delta_vs_stale` | 4 | +1.840 | +1.172 | +1.881 | +0.0000 |
| `development_full_vs_partial` | 2 | +2.440 | +2.485 | -0.162 | +8.8042 |
| `development_same_count` | 10 | +0.130 | +0.067 | +0.248 | +0.0034 |
| `fixed_signal_vs_random_same_k` | 232 | -0.420 | -0.382 | +0.499 | +0.0145 |
| `matched_selected_count_schedule` | 12 | -0.745 | -0.604 | +0.692 | +0.0431 |
| `represented_mass_vs_unrepresented_same_selector_k` | 36 | -0.099 | +0.064 | +0.069 | +0.0000 |
| `same_budget_ceiling` | 12 | -10.920 | -10.464 | +4.942 | -4.0296 |
| `setting_transfer_server_vs_random` | 6 | +0.910 | +0.535 | -0.438 | +0.0034 |
| `stale_vs_fresh` | 4 | -3.815 | -3.363 | -0.837 | -0.0000 |
| `ten_client_selector_vs_random` | 2 | +0.150 | -0.325 | -1.088 | +0.0336 |
| `tuning_confirmation_seed44_vs_random` | 24 | -0.354 | -0.778 | +0.089 | +0.0034 |
| `utility_ablation_vs_server` | 11 | +0.893 | +0.434 | +0.314 | -0.0003 |

## Reading these comparisons

An average paired difference is only meaningful for the contrast named in that row category. The paired CSV exposes whether optimizer steps, processed samples and replay samples actually match. A matching selected-client count does not force the same data volume. A positive accuracy difference can coexist with higher byte cost, worse forgetting or lower participation fairness. The fixed signal matrix and utility ablations are sparse single-seed cells, so their row differences are case studies rather than replicated estimates.

For the most complete mechanism account, join each pair’s semantic IDs to the job register and round trajectory register, then inspect per-run `decisions`, `counterfactuals`, `communication_events`, `communication_clients`, and `ground_truth_comparison` raw artifacts. The data/checksum manifest makes those joins auditable.
