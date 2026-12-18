"""Prespecified real CIFAR window intervention panel."""
from itertools import product
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]
from campaign_matrix import canonical_selector
SELECTORS=tuple(canonical_selector(x) for x in ("A06-M1","A13-M3","A57-M1","A103-M1","A138-M3","A164-M1","A187-M1","U09-A06-M3"))
SEEDS=(42,43,44)
SETTINGS=tuple(f"IS{i:02d}" for i in range(27))
EXTRA_SELECTORS=tuple(canonical_selector(x) for x in ("A199-M1","A251-M1"))
DELAY_SELECTORS=tuple(canonical_selector(x) for x in ("A255-M1","R28-A255-M1","R29-A255-M1","R30-A255-M1","R31-A255-M1"))
DELAY_SETTINGS=("IS00","IS10","IS18","IS19")
def selectors(sid):
    base=(*SELECTORS,*EXTRA_SELECTORS) if sid in SETTINGS[18:] else SELECTORS
    return (*base,*DELAY_SELECTORS) if sid in DELAY_SETTINGS else base
def catalog():
    result=[]
    for sid in SETTINGS:
        path="configs/sync/settings/"+sid+".json"
        s=json.loads((ROOT/path).read_text())
        result.append({"id":sid,"name":s["setting_name"],"kind":s["setting"],"path":path})
    return result
def ids():
    from campaign_matrix import experiment_id
    return {experiment_id(s,seed,3,x) for s,seed in product(SETTINGS,SEEDS) for x in (*selectors(s),"B-RANDOM")}|{experiment_id(s,seed,5,"B-FULL") for s,seed in product(SETTINGS,SEEDS)}
def cases(sid=None):
    from research_methodologies import resolve_selector
    for x in selectors(sid):
        a=resolve_selector(x)
        if a is None:raise ValueError("unknown intervention selector")
        yield a["id"],a["signal"],a["method"],a["policy"],a["flags"]
    yield "B-RANDOM","none","baseline","random",[]
def analyze(ledger,out):
    from shift_domain_campaign import analyze as base
    result=base(ledger,out,expected=ids(),settings=SETTINGS,seeds=SEEDS,
                semantics="Matched clean-source CIFAR intervention panel; original validation/test labels stay clean and concept runs additionally report the changed rule on identical examples. Injected patch dependence guarantees are limited to assigned codes/window marginals; source rank ground truth is not transformed image distance.")
    from shift_harm_analysis import analyze as harm
    harm(ledger,out)
    from final_research_analysis import analyze_interventions
    advanced=analyze_interventions(ledger)
    (Path(out)/"advanced_intervention_analysis.json").write_text(json.dumps(advanced,indent=2,allow_nan=False)+"\n")
    return result
if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--ledger",required=True);p.add_argument("--output",required=True);a=p.parse_args()
    analyze(a.ledger,a.output)
