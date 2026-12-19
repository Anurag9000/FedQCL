"""Scientific screening of finite FedQCL descriptors without pair allowlists."""
import csv
import json
import re
import runpy
import subprocess
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'output/audit'
SYNC = ROOT / 'system/flcore/sync'
AXES = json.loads((ROOT / 'configs/sync/signal_operator_axes.json').read_text())
SIGNALS = AXES['signals']
OPERATORS = AXES['operators']
RESEARCH = {int(r['id'][1:]): r['description'] for r in
            runpy.run_path(str(SYNC / 'research_registry.py'))['RESEARCH']}

# Each trait identifies an observable or an intermediate retained by the extractor,
# independently of which pair dispatches are currently enabled.
TRAITS = {}
def traits(label, ids):
    for id_ in map(int, ids.split()):
        TRAITS.setdefault(id_, set()).add(label)

traits('ordered_mass', '1 14 18 22 26 29 34 36 39 40 42 43 45 47 51 57 58 59 60 62 69 77 80 82 84 85 95 96 97 98 100 103 107 108 109 115 116 117 134 140 150 166 167 181 182 183 185 192 195 212 222 226 240 241')
traits('category_mass', '2 6 18 21 43 49 50 65 74 79 153 164 168 173 174 175 176 181 185 193 217 221 226 251')
traits('composition', '6 21 79 164 251')
traits('quantiles', '1 14 18 22 26 29 34 36 39 40 42 45 47 49 51 57 58 59 60 62 69 77 80 82 84 85 95 96 97 98 100 103 107 108 109 115 116 117 134 140 150 166 167 182 183 192 195 212 222 226 240 241')
traits('paired_geometry', '74 173 174 175 176 50')
traits('class_strata', '1 14 21 42 58 62 80 164 166 167 185 192')
traits('moments', '1 10 11 12 16 35 62 67 80 81 140 169 170 171 172')
traits('matrix', '10 12 15 16 19 28 32 35 52 67 81 86 87 91 159 169 170 171 172 191 200 220 232 250')
traits('subspace', '19 191')
traits('occupancy', '63')
traits('path', '33 93 94')
traits('projected_quantiles', '17')
traits('rff', '13 61')
traits('circle', '175')
traits('copula', '74')
traits('texture', '174')
traits('bit_codes', '50 173 176')
traits('hurdle', '102')
traits('diagram', '136 239')
traits('diffusion', '92')
traits('heat', '92 137')
traits('resistance', '224')
traits('crossmatch', '209')
traits('graph_edge', '209 210')
traits('anchors', '142')
traits('uncertainty', '235')
traits('characteristic', '199')
traits('haar', '201')
traits('lancaster', '138')
traits('compensation', '218')
traits('cca', '237')
traits('distance_covariance', '73')
traits('conditional_distance_covariance', '188')
traits('sparse_evidence', '177 178')
traits('profile', '30 31 53 54 110 118 120 121 122 128 130 131 132 141 143 154 155 156 163 164 165 168 179 183 186 189 194 196 198 202 203 204 205 214 215 217 218 219 227 228 237 242 243 246 247 252 253')
traits('dose_grid', '110 118 120 128 130 131 132 154 155 156 163 183 186 194 198 205 217 228 246 252 253')
traits('frequency', '202')
traits('phase', '203')
traits('robust_location', '164 230 231 234')
traits('direction', '5 7 8 10 11 24 99 101 119 125 165 169 170 171 172 184')
traits('rank', '49 101 119 125 179 212')
traits('scalar', '55 82 104 106 123 139 145 190 197 206 207 208 229 233 236 238 244 245 248 249 254')
traits('gated', '187 255 256 257')
traits('low_support', '71 75 76 78 82 84 85 86 87 91 92 136 137 139 144 160 180 209 210 217 225 233 236 239 254')
traits('variation', '4 9 23 25 27 30 31 37 38 41 44 46 48 53 54 56 64 65 66 68 70 71 72 73 75 76 78 83 88 89 90 92 99 101 105 110 111 112 113 114 118 119 120 121 122 124 125 126 127 129 130 131 132 133 135 141 143 144 146 147 148 149 151 152 157 158 160 161 162 165 177 178 179 180 184 186 189 196 202 203 204 205 211 213 214 215 216 218 219 222 223 225 227 228 230 231 234 235 237 242 243 246 247 252 253')
# Early signal block descriptions reviewed against the extractors. The later
# descriptions come from the signal-only portion of research_registry.py.
CORE = '''
activation marginals and class prototypes on a fixed encoder
per-public-anchor predictive class simplex rows
bounded replay loss and within-task loss change by past head
gradient angle and negative inner-product risk by past task
fixed-encoder class centroid vectors
current and historical class-count probability rows
cached signed completed update in native parameter coordinates
current and replay gradient sketches
virtual SGD transfer effects by task
projected gradient first and raw second moments
class-conditioned head-gradient marginal moments
joint feature residual and loss moments
kernel mean embeddings with shared feature map
class-conditioned loss tails and loss distributions
empirical Fisher matrix in shared coordinates
activation first and second moments
five quantiles per shared unit projection
four ordinal occupancy bins per public projection
top gradient subspace in shared sketch coordinates
projected gradient curvature summaries
class-conditioned predicted-label rows
margin and confidence geometry summaries
gradient cancellation and resultant measures
class cluster and centroid geometry
replay age support and loss descriptors
preactivation marginal probes by layer
batch-normalization shift summary
matched public-anchor linear Gram matrix
robust activation marginal quantile landmarks
paired perturbation response
residual-path responses
coactivation matrix and moments
six-round ordered temporal feature path
per-layer error marginal probes
joint preactivation raw moments
synaptic contribution marginals
ReLU boundary proximity summaries
gradient propagation descriptors
gradient-activation products
signed layer-parameter gradient marginals
normalization response descriptors
class-conditioned preactivation marginals
neuron histogram discrepancy using preactivations
synaptic utilization profile
spatial per-channel activation marginals
cross-layer transformation summary
gradient-weight product marginals
gradient sparsity summary
activation spectrum and normalized spectral mass
binary activation pattern mass
input-sensitivity marginals
spatial Gram matrix
pooling response profile
spatial frequency response
scalar cross-layer similarity
model and data deviation factor summary
raw input channel marginals
class-conditioned raw input marginals
PCA residual observation distribution
reference-neighbor distance distribution
kernel mean of joint observations
loss-conditioned gradient moments or loss-associated marginals
paired public-anchor correctness occupancy
bidirectional virtual transfer effects
calibration-bin support and calibration errors
gradient loss-tail associations
projected model Fisher structure
raw spatial summaries
robust distribution shape and marginal observations
energy concentration descriptors
finite-probe neural information estimates
kernel dependence summaries
distance correlation and dependence profile
multivariate fixed rank-grid probabilities
mixed cumulant summaries
higher-order information estimates
reference-density observation distribution
density-ratio summary
fixed mixture-component occupancy fractions
density-conditioned loss distribution
output covariance and means
boundary sensitivity estimates from capped probes
internal intervention effects
Hessian spectral law approximated by a bounded probe
Jacobian singular spectrum from bounded probe
projected Gauss-Newton matrix
matched-input neural tangent kernel matrix
natural gradient summary
local learning-rate responses
neural collapse summaries
regularized precision matrix
activation graph and spectral descriptors
temporal dependence and six-round ordered path
drift path over six consecutive observations
input attribution marginals
'''.strip().splitlines()
assert len(CORE) == 95
SOURCES = ('tier_a_signals expanded_signals layer_signals audit_signals research_signals '
           'research_functional shift_signals research_followup research_joint_windows '
           'research_remaining research_final research_monitoring research_updates').split()
SOURCE_TEXT = {name: (SYNC / (name + '.py')).read_text().splitlines() for name in SOURCES}
CORE_KINDS = ('tier_a_features tier_a_functional tier_a_replay_loss tier_a_interference '
              'tier_a_prototypes tier_a_distributions tier_a_cached_update tier_a_gradients').split()
ALIASES = {18:'support_coverage'}
def source_refs(i, name):
    needle = CORE_KINDS[i-1] if i <= 8 else ALIASES.get(i, name)
    hits = []
    for module, lines in SOURCE_TEXT.items():
        for line_no, line in enumerate(lines, 1):
            if re.search(r"""['"]""" + re.escape(needle) + r"""['"]""", line):
                hits.append((module, line_no, 'if ' in line or 'elif ' in line))
    hits.sort(key=lambda item: not item[2])
    return ' | '.join(f'system/flcore/sync/{m}.py:{line}' for m,line,_ in hits[:5]) or f'system/flcore/sync/research_registry.py ({name})'

# Positive rules require the measured representation, not a merely reshapeable array.
RULES = {}
def rule(ops, inputs, requirement, use, caveat):
    for op in ops.split():
        assert op not in RULES, op
        RULES[op] = (set(inputs.split()), requirement, use, caveat)

rule('kl reverse_kl jeffreys js tv hellinger triangular renyi density_power pearson_chi2 neyman_chi2 chernoff jensen_renyi bhattacharyya',
     'category_mass ordered_mass', 'aligned probability rows with common category/bin identities',
     'compare changes in probability mass without inventing distances between categories',
     'normalize each homogeneous row; for sparse or directed divergences define zero-mass handling and direction')
rule('aitchison','composition','exchangeable compositional parts with scientific meaning in log ratios',
     'compare relative composition changes','specify zero replacement; structural absences cannot be smoothed as sampling zeros by default')
rule('ks cvm anderson_darling w1 w2 kuiper','ordered_mass','genuinely ordered scalar support with comparable units',
     'compare shifts along the observation axis','keep bins fixed; use descriptive discrepancy without classical test p-values')
rule('sinkhorn','ordered_mass paired_geometry','mass and a fixed transport ground cost',
     'measure how far mass moves with an entropic scale control','set physical/code geometry, regularization and convergence and justify cost vs exact W1/W2')
rule('energy ball_divergence gaussian_mmd laplacian_mmd multiscale_mmd','ordered_mass paired_geometry',
     'shared support geometry with the required metric or kernel','detect geometric redistribution of mass',
     'fix metric or bandwidth before evaluation; interpret results at descriptor resolution')
rule('conditional_mmd conditional_energy','class_strata','common named condition strata and per-stratum distribution support',
     'find shifts within conditions without conflating condition prevalence','preserve class/task rows; require within-stratum overlap and report missing support')
rule('gaussian_ot gaussian_kl gaussian_jeffreys mahalanobis shrinkage_mahalanobis standardized_max standardized_rms',
     'moments ordered_mass','aligned estimated means and dispersions from actual observations',
     'quantify location or location/dispersion change under a moment model','keep covariance basis fixed; use ridge or diagonal estimates as appropriate')
rule('bures log_euclidean affine_invariant logdet directed_logdet von_neumann shrinkage_bures',
     'matrix moments','aligned PSD matrices or PSD covariances recovered from retained moments',
     'quantify changes in second-order geometry','declare centering and ridge, and distinguish PSD Gram operators from signed curvature')
rule('angular','direction','a homogeneous directional vector with shared coordinate basis',
     'compare direction independent of magnitude','require nonzero comparable vectors and retain a separate magnitude score')
rule('rank_spearman','rank','matched coordinates where rank reordering carries scientific meaning',
     'compare order of matched features or observations','record ties and mark constant rank vectors unavailable')
rule('canberra bray_curtis','variation direction profile','aligned, commensurate non-scalar coordinates',
     'compare relative coordinate change across matched summaries','group physically different quantities into separate blocks and define zero support')
rule('principal_angles chordal','subspace','fixed-rank aligned projectors',
     'compare subspace rotation independently of basis signs','require common rank, coordinates and sufficient eigengap')
rule('jaccard dice','occupancy','matched binary or fuzzy occurrence coordinates',
     'compare overlap under sparse paired events','preserve common anchor identity and report event support')
rule('functional dtw frechet derivative_functional sobolev_path','path','ordered observations with declared lag and time semantics',
     'detect changes in trajectory level, slope or shape','compare only matched causal windows; warping needs a scientific timing-invariance assumption')
rule('quantile_w1 quantile_w2 upper_tail_quantile lower_tail_quantile','quantiles','matched monotone quantile grids on the same observations',
     'compare shifts in central or tail quantiles','define tail direction, grid resolution, endpoint policy, and sufficient effective support')
rule('sliced_wasserstein max_sliced_wasserstein sliced_wasserstein2 max_sliced_wasserstein2',
     'projected_quantiles','common projection directions and quantile grid',
     'measure average or worst projected distribution shift','fix projections and quadrature and do not infer exact joint transport')
rule('circular_w1 circular_w2','circle','mass on a fixed circular variable','respect wrap-around of orientation','retain phase origin and periodic units')
rule('copula_mmd copula_w1 copula_w2 copula_sinkhorn copula_tail_coexceedance','copula',
     'multivariate common normalized rank grid','compare dependence without changing marginal scales','fix dimension, rank handling, and tail cells')
rule('glcm_w1 glcm_w2','texture','two directional intensity-pair probability tables',
     'transport mass over intensity-pair space','preserve direction and fix bin calibration')
rule('lbp_hamming_w1','bit_codes','mass on equally defined bit codewords',
     'compare near patterns based on bit flips','fix the codebook and use a bit-flip ground cost')
rule('hellinger_kantorovich unbalanced_w1','hurdle','positive submass with scientifically meaningful missing mass',
     'compare mass and movement jointly','retain absolute positive mass and predeclare mass penalty')
rule('hurdle_quantile_w1 hurdle_quantile_w2','hurdle','zero fraction plus conditional positive quantiles',
     'separate activation incidence from positive amplitude drift','use a common quantile grid and minimum positive support')
rule('persistence_landscape betti_curve persistence_silhouette persistence_image_l1 persistence_image_l2',
     'diagram','actual finite persistence pairs with common filtration and homology degree',
     'compare a fixed vectorization of the topology','recompute from pairs, not from another lossy vectorization; fix grid and weights')
rule('graph_diffusion','diffusion','matched-node graph or aligned diffusion representation',
     'compare graph diffusion operators','require node correspondence and common diffusion time')
rule('graph_heat_trace','heat','graph Laplacian spectrum or a fixed heat trace',
     'compare graph spectral scales invariant to node permutations','fix Laplacian normalization and heat times')
rule('resistance_matrix','resistance','matched graph-node resistance matrices',
     'compare changes in effective network connectivity','require connected graphs and coordinate alignment')
rule('orthogonal_procrustes','anchors','matched anchor rows with justified orthogonal equivalence',
     'compare embeddings after removing arbitrary rotations','fix exemplars and distinguish alignment loss from scale changes')
rule('uncertainty_lcb','uncertainty','estimate and comparable uncertainty bound',
     'discount apparent changes that can be explained by uncertainty','do not interpret descriptive bounds as confidence intervals without calibration')
rule('characteristic_l2 characteristic_weighted_l2','characteristic','matched complex characteristic-function frequencies',
     'compare transform profiles with fixed frequency weights','preserve real/imaginary pairs and predeclare weights')
rule('itakura_saito','haar','positive, comparable multiscale energy coordinates',
     'detect relative spectral-energy changes','separate energies from dispersions, and floor zeros consistently')
rule('lancaster_profile_l2','lancaster','joint-versus-marginal Lancaster interaction terms',
     'measure change in multivariate interaction','retain the same joint variables and estimator normalization')
rule('exact_crossmatch','crossmatch','crossmatch estimator or matching statistic with stated interpretation',
     'compare matched reference-versus-local mixing scores','repository naming uses MST edge mixing; do not report minimum matching or exact p-values')
rule('generalized_graph_edge_count','graph_edge','within-group graph-edge counts with a shared null scale',
     'compare within-sample edge excess across joint windows','fix graph construction, sample sizes and edge weighting')
rule('compensation_profile','compensation','same signed stage-by-stage restoration or lesion increments',
     'separate compensation and deterioration along the intervention path','keep common intervention grid')
rule('cca_profile_l2','cca','matched canonical correlation and generalization traces',
     'compare dependence across aligned CCA modes','fix rank, regularization, and discovery/evaluation split')
rule('distance_covariance_profile','distance_covariance','same variables and distance covariance coordinates',
     'compare the strength of nonlinear association','fix distance scaling and support')
rule('conditional_distance_covariance','conditional_distance_covariance','joint observations in comparable condition strata',
     'compare nonlinear association after stratification','require overlap and distinguish conditional mutual information from distance covariance')
rule('higher_criticism berk_jones','sparse_evidence','common null-calibrated sparse evidence coordinates',
     'compare sparse shift evidence using different aggregation sensitivity','operator compares already aggregated profiles; calibration and dependence govern inference')
rule('profile_l1','profile','matched, commensurate response coordinates','compare response level across common interventions',
     'split blocks in different units and retain named coordinates')
rule('profile_slope','dose_grid','fixed quantitative intervention axis with at least two levels',
     'compare slope separately from response level','use actual spacings and avoid mixing controls with levels')
rule('frequency_weighted_l1','frequency','matched two-band frequency responses','emphasize selected parts of the frequency response','predeclare weights and preserve units')
rule('phase_contrast','phase','matched phase-grid responses','measure phase-dependent changes while removing common offset','retain constant-shift comparison separately')
rule('robust_standardized_rms robust_standardized_max','robust_location','aligned robust location and scale estimates',
     'compare typical shifts or the most affected coordinate relative to spread','set a scale floor and require sufficient observations for MAD')
assert set(RULES) == set(OPERATORS), (set(OPERATORS)-set(RULES), set(RULES)-set(OPERATORS))

DEFAULT_TV = {18, 43, 50, 74, 79, 96, 97, 98, 100, 103, 107, 108, 109, 115, 116, 117, 134}
DEFAULT_JS = {2, 6, 21}
ORDERED_REQUIRING_QUALIFICATION = {18, 57, 58, 62, 82, 84, 85, 97, 107, 150, 167, 183, 195, 212, 222, 226, 240, 241}
QUANTILE_OPS = {'quantile_w1', 'quantile_w2', 'upper_tail_quantile', 'lower_tail_quantile'}
ORDERED_OPS = {'ks','cvm','anderson_darling','kuiper','w1','w2'}
MAT_OPS = {'bures','log_euclidean','affine_invariant','logdet','directed_logdet','von_neumann','shrinkage_bures'}

def assess(i, op, observed):
    inputs, requirement, purpose, condition = RULES[op]
    match = sorted(observed & inputs)
    if 'gated' in observed:
        return 'CROSS','COMPOSITE_OR_AVAILABILITY', 'The signal is a gated diagnostic or availability record. The operator would either ignore which measurements are missing or reinterpret availability as measured change.', condition
    if (op == 'tv' and i in DEFAULT_TV) or (op == 'js' and i in DEFAULT_JS):
        return 'CROSS','DUPLICATES_DEFAULT', 'On the same normalized rows this reproduces the signal’s default score.', condition
    if op == 'bray_curtis' and 'category_mass' in observed and 'variation' not in observed:
        return 'CROSS','DUPLICATES_TV', 'On equal-mass nonnegative rows the absolute-difference numerator divided by total mass equals total variation.', condition
    if i == 43 and (op in ORDERED_OPS or op in QUANTILE_OPS or op == 'sinkhorn'):
        return 'CROSS','REPEATS_PREACTIVATION', 'The ordinal view would reuse the preactivation observations in A26. Retain A43’s distinct histogram-summary interpretation and compare the underlying ordered data in A26.', condition
    if i == 94 and 'path' in inputs:
        return 'CROSS','REPEATS_TEMPORAL_PATH', 'The six-round path shares the same observed trajectory with A93. Count one path experiment for this operator.', condition
    if op == 'exact_crossmatch' and i == 209:
        return 'CROSS','OPERATOR_MISLABEL', 'The implemented comparison uses MST cross-edge mixing and a standardized effect. It does not compute exact minimum-matching crossmatch. Renaming or changing the statistic requires a separate specification.', condition
    if op == 'sliced_wasserstein' and i == 17:
        return 'CROSS','NEAR_DEFAULT', 'Both scores summarize absolute differences on the same five projected quantile landmarks. Keep the native baseline and use mean versus maximum or W2 to change the comparison objective.', condition
    if not match:
        if 'scalar' in observed and op in {'angular','canberra','bray_curtis','rank_spearman'}:
            detail = 'A scalar aggregate cannot define direction or ranks. The scalar relative-distance alternatives are rescalings of one coordinate and provide no useful independent comparison here.'
        elif 'category_mass' in observed and op in ORDERED_OPS:
            detail = 'The category identifier is not a distance or an ordinal observation. Use a declared geometry-specific operator when one exists.'
        elif op in MAT_OPS:
            detail = 'A vector of statistics or a histogram does not supply an aligned covariance, Gram, Fisher or other PSD object. Reshaping the vector would change the measurement.'
        elif 'rff' in observed and op in {'multiscale_mmd','conditional_mmd'}:
            if op == 'conditional_mmd' and i == 13:
                return 'CROSS','NEEDS_STRATA', 'A shared RFF mean supplies a kernel discrepancy. The unconditional report lacks aligned class-conditional RFF groups for a separate conditional estimand.', condition
            return 'TICK','SHARED_KERNEL_EMBEDDING','The shared RFF mean gives a kernel discrepancy by taking the norm of the difference; use a feature map and bandwidth panel fixed across observations.',condition
        elif 'rff' in observed and op in {'gaussian_mmd','laplacian_mmd'}:
            return 'TICK','KERNEL_MAP_ADAPTER','Refit the shared finite feature map for the requested kernel over the same inputs; distance between the transmitted means then measures the corresponding approximate MMD.', 'Single-kernel versus multiscale is a sensitivity comparison; fix the map seed and report sketch error.'
        else:
            detail = f'This signal does not establish {requirement}. Reinterpreting the available dimensions as the missing object would introduce a different estimand.'
        return 'CROSS','INPUT_CONTRACT_UNMET',detail,condition
    if op in {'dtw','frechet'}:
        return 'CROSS','TIME_ALIGNMENT_CHANGES_ESTIMAND','A fixed-round federated observation window has meaningful round identity. Warping can hide the delayed shift or recovery the signal was designed to detect. The aligned functional comparison keeps time identity.',condition
    if op == 'sinkhorn' and 'ordered_mass' in match and 'paired_geometry' not in observed:
        return 'CROSS','ONE_DIMENSIONAL_TRANSPORT_CONTROL','Exact one-dimensional W1/W2 already measure mass displacement on this support. A regularized score is mathematically possible but does not justify a separate screen without a smoothing or solver research question.',condition
    if 'low_support' in observed or (i in ORDERED_REQUIRING_QUALIFICATION and op in QUANTILE_OPS):
        caveat = 'Require effective-support and split-half stability checks on this capped or dependent probe before campaign promotion. ' + condition
        return 'TICK','RELIABILITY_CONDITIONAL',f'Compatible through {", ".join(match)}. The operator can {purpose}.',caveat
    return 'TICK','REPRESENTATION_AND_OBJECTIVE_MATCH',f'Compatible through {", ".join(match)}. The operator can {purpose}.',condition

def build():
    fields = ('signal_id signal operator verdict reason_code signal_observable typed_features '
              'operator_input rationale conditions evidence').split()
    rows = []
    for signal in SIGNALS:
        i = int(signal['id'][1:])
        name = signal['signal']
        description = CORE[i-1] if i <= 95 else RESEARCH[i]
        observed = TRAITS.get(i,set())
        source = source_refs(i,name)
        for op in OPERATORS:
            verdict, code, rationale, conditions = assess(i,op,observed)
            needed = RULES[op][1]
            rows.append(dict(zip(fields,(signal['id'],name,op,verdict,code,description,
                         ', '.join(sorted(observed)) or 'signal-specific aggregate only',needed,
                         f'{name} measures {description.rstrip(".")}. {rationale}',
                         conditions,source))))
    keys = {(r['signal_id'],r['operator']) for r in rows}
    expected = {(s['id'],op) for s in SIGNALS for op in OPERATORS}
    assert len(SIGNALS)==257 and len(OPERATORS)==106
    assert len(rows)==27242 and keys==expected
    assert all(all(str(r[key]).strip() for key in fields) for r in rows)
    accepted=[r for r in rows if r['verdict']=='TICK']
    for name, subset in [('independent_pair_audit.csv', rows), ('independent_valid_pair_ledger.csv', accepted)]:
        with (OUT/name).open('w',newline='',encoding='utf-8-sig') as f:
            w=csv.DictWriter(f,fieldnames=fields)
            w.writeheader()
            w.writerows(subset)
        with (OUT/name).open(encoding='utf-8-sig',newline='') as f:
            assert list(csv.DictReader(f)) == subset
    return rows

def report(rows):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
    from xml.sax.saxutils import escape

    pdf=ROOT/'output/pdf/independent_signal_operator_audit.pdf'
    revision=subprocess.check_output(['git','rev-parse','--short=12','HEAD'],cwd=ROOT,text=True).strip()
    styles=getSampleStyleSheet()
    story=[]
    def p(content,style='BodyText'):
        story.append(Paragraph(escape(content),styles[style]))
        story.append(Spacer(1,6))
    def table(data,widths):
        tab=Table(data,colWidths=widths,repeatRows=1,hAlign='LEFT')
        tab.setStyle(TableStyle([
          ('BACKGROUND',(0,0),(-1,0),colors.HexColor('#16445A')),
          ('TEXTCOLOR',(0,0),(-1,0),colors.white),
          ('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),
          ('FONTSIZE',(0,0),(-1,-1),9),
          ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#EFF5F6')]),
          ('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5),
        ]))
        story.append(tab)
        story.append(Spacer(1,8))

    counts=Counter(r['verdict'] for r in rows)
    reasons=Counter((r['verdict'],r['reason_code']) for r in rows)
    p('FedQCL signal and operator audit','Title')
    p(f'Kakarot main, source revision {revision}. 257 signals × 106 named operators. Native defaults are outside the Cartesian product.')
    table([['Pairs reviewed','Tick','Cross'],[f"{len(rows):,}",f"{counts['TICK']:,}",f"{counts['CROSS']:,}"]],[140,110,110])
    p('Decision basis','Heading2')
    p('Each verdict joins a source-derived signal description and measured-representation tags to an independently specified operator contract. The input catalog supplies only signal IDs, names and operator names. The builder never loads the prior tick/cross artifacts, allowlist, exclusion rules or registered comparison counts.')
    p('A tick identifies a well-defined candidate with a scientific use on the same underlying observable. Some ticks require a new summary or dispatch route and some require reliability qualification. A cross excludes a pair from this screen. A different observable, scaling contract or research question can change that decision.')
    p('The CSV contains all 27,242 verdicts, input requirements, conditions and source pointers. The valid-pair ledger is a subset for future experiment design. It contains no completed job or ready-to-launch claims. The same representation rule can support many verdicts and expert judgment is encoded in the reviewed signal tags and operator criteria. Per-pair reasoning was applied programmatically.')
    table([['Verdict','Reason','Pairs'], *[[v,c.replace('_',' ').title(),f'{n:,}'] for (v,c),n in sorted(reasons.items())]], [64,295,70])
    p('Examples and limits','Heading2')
    samples=[('A06','w1'),('A06','aitchison'),('A14','sinkhorn'),('A17','sliced_wasserstein'),('A93','derivative_functional'),('A164','robust_standardized_max'),('A136','persistence_image_l1'),('A210','exact_crossmatch')]
    for sid,op in samples:
        row=next(r for r in rows if (r['signal_id'],r['operator'])==(sid,op))
        p(f"{sid} / {op} / {row['verdict']} — {row['rationale']} {row['conditions']}")
    p('Methods references','Heading2')
    for title,url in (
      ('Gretton et al., A Kernel Two-Sample Test','https://jmlr.org/papers/v13/gretton12a.html'),
      ('Peyré and Cuturi, Computational Optimal Transport','https://arxiv.org/abs/1803.00567'),
      ('Gibbs and Su, On choosing and bounding probability metrics','https://arxiv.org/abs/math/0209021'),
      ('Bhatia, Jain and Lim, On the Bures-Wasserstein distance','https://arxiv.org/abs/1712.01504'),
      ('Adams et al., Persistence Images','https://jmlr.org/papers/v18/16-337.html'),
      ('Bubenik, Statistical Topological Data Analysis using Persistence Landscapes','https://jmlr.org/papers/v16/bubenik15a.html'),
    ):
        p(title+' — '+url)
    p('Operator counts','Heading2')
    by_op=Counter((r['operator'],r['verdict']) for r in rows)
    table([['Operator','Tick','Cross'],*[[op,by_op[op,'TICK'],by_op[op,'CROSS']] for op in OPERATORS]], [270,80,80])
    def footer(canvas,doc):
        canvas.setFont('Helvetica',8)
        canvas.drawString(50,26,'FedQCL | Independent candidate screen')
        canvas.drawRightString(A4[0]-50,26,str(doc.page))
    SimpleDocTemplate(str(pdf),pagesize=A4,title='FedQCL independent signal and operator audit',
                      leftMargin=50,rightMargin=50,topMargin=42,bottomMargin=45).build(
                          story,onFirstPage=footer,onLaterPages=footer)
    print(dict(counts))
    print(dict(reasons))

if __name__=='__main__':
    report(build())
