"""Adaptive participation panel with per-source matched-count and byte controls."""
from itertools import product
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]
from campaign_matrix import canonical_selector
SELECTORS=tuple(canonical_selector(x) for x in ("R09-A06-M1","D15-A103-M1","D20-A164-M1","A13-M3"))
SETTINGS=("S09","IS09")
SEEDS=(42,43,44)
THRESHOLDS=(.1,.25)
def catalog():
    rows=[]
    for sid in SETTINGS:
        path="configs/sync/settings/"+sid+".json";spec=json.loads((ROOT/path).read_text())
        rows.append({"id":sid,"name":spec["setting_name"],"kind":spec["setting"],"path":path})
    return rows
def cases():
    from research_methodologies import resolve_selector
    for ident in SELECTORS:
        x=resolve_selector(ident)
        if x is None:raise ValueError("unknown budget selector")
        yield x["id"],x["signal"],x["method"],x["policy"],x["flags"]
def ids():
    from campaign_matrix import threshold_id,experiment_id
    primary={threshold_id(s,seed,tau,x) for s,seed,tau,x in product(SETTINGS,SEEDS,THRESHOLDS,SELECTORS)}
    return primary|{x+suffix for x,suffix in product(primary,("__selection-random__control-matched-count","__selection-random__control-matched-bytes"))}|{experiment_id(s,seed,k,name) for s,seed,(k,name) in product(SETTINGS,SEEDS,((3,"B-RANDOM"),(5,"B-FULL")))}
def analyze(ledger,out):
    from shift_domain_campaign import analyze as base
    return base(ledger,out,expected=ids(),settings=SETTINGS,seeds=SEEDS,
        semantics="Prespecified adaptive threshold participation panel; realized count and communication matched random controls depend on their own source trajectory. Nominal thresholds are practical effect thresholds, not p-values.")
if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--ledger",required=True);p.add_argument("--output",required=True);a=p.parse_args()
    analyze(a.ledger,a.output)
