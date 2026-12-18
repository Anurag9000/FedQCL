"""Small prespecified real CIFAR-100 domain-generalization panel.

Six new class-conditional rank-domain settings preserve all source images,
labels and workloads. S01 and S09 are stable/common-shift controls. This
does not create synthetic corruption, parity or concept-label perturbations.
"""
from itertools import product
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]
from campaign_matrix import canonical_selector
SELECTORS=tuple(canonical_selector(x) for x in ("A06-M1","A06-M3","A13-M3","A57-M1","A103-M1","A145-M3","A164-M1",
           "A173-M1","A174-M1","A175-M1","R11-A06-M1","U08-A06-M3","U09-A06-M3","U10-A06-M3"))
SEEDS=(42,43,44)
SETTINGS=("S01","S09","DS01","DS02","DS03","DS04","DS05","DS06")
def catalog():
    out=[]
    for sid in SETTINGS:
        path="configs/sync/settings/"+sid+".json"
        s=json.loads((ROOT/path).read_text())
        if s["setting_id"]!=sid:raise ValueError("domain setting ID")
        out.append({"id":sid,"name":s["setting_name"],"kind":s["setting"],"path":path})
    return out
def ids():
    from campaign_matrix import experiment_id
    return {experiment_id(s,seed,3,x) for s,seed,x in product(SETTINGS,SEEDS,(*SELECTORS,"B-RANDOM"))}|{experiment_id(s,seed,5,"B-FULL") for s,seed in product(SETTINGS,SEEDS)}
def cases():
    from research_methodologies import resolve_selector
    for x in SELECTORS:
        a=resolve_selector(x)
        if a is None:raise ValueError("missing domain selector "+x)
        yield a["id"],a["signal"],a["method"],a["policy"],a["flags"]
    yield "B-RANDOM","none","baseline","random",[]
def analyze(ledger,out,expected=None,settings=SETTINGS,seeds=SEEDS,semantics=None):
    expected=ids() if expected is None else expected
    from run_campaign import valid
    from analyze_controlled_campaign import flatten,truth_stats,baseline_deltas,seed_summary,csv_rows
    jobs=[json.loads(l) for l in Path(ledger).read_text().splitlines()]
    train=[j for j in jobs if j["kind"]=="train"]
    if {j["semantic_id"] for j in train}!=expected or len(train)!=len(expected):raise ValueError("incomplete domain ledger")
    rows=[];truth_cache={}
    for job in train:
        if not valid(job):raise ValueError("unverified domain experiment "+job["semantic_id"])
        root=Path(job["artifacts"][0]).parent
        summary=json.loads((root/"final_summary.json").read_text())
        audit=json.loads((root/"analysis/ground_truth_comparison.json").read_text())
        key=(job["config"]["setting_id"],job["config"]["partition_seed"])
        if key not in truth_cache:truth_cache[key]=truth_stats(root/"ground_truth")
        rows.append(flatten(job,summary,audit,truth_cache[key]))
    deltas=baseline_deltas(rows);seed=seed_summary(rows,deltas,seeds)
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    csv_rows(out/"domain_matrix.csv",rows);csv_rows(out/"domain_baseline_deltas.csv",deltas);csv_rows(out/"domain_seed_summary.csv",seed)
    result={"schema":1,"training_runs":len(rows),"ids":sorted(expected),"settings":list(settings),
            "seeds":list(seeds),"results":rows,"matched_groups":len(truth_cache),
            "semantics":semantics or "Prespecified three-seed descriptive paired generalization panel; no claim of confirmatory statistical power. No model selection on held-out test metrics."}
    (out/"domain_matrix.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    return result
if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--ledger",required=True);p.add_argument("--output",required=True);a=p.parse_args()
    analyze(a.ledger,a.output)
