#!/usr/bin/env python3
"""Give saved selective-participation runs semantic paths and retain old aliases.

The run config and source artifacts remain byte-for-byte unchanged. The new
directory name and a canonical_naming.json sidecar provide the new identifier;
the previous path becomes a relative symlink for old ledgers and scripts.
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"scripts"),str(ROOT/"system")]
from campaign_matrix import canonical_selector
from selector_naming import _slug,selector_dimensions

RUN_NAME=re.compile(r"^(?P<setting>[^-]+)-seed(?P<seed>\d+)-(?P<rest>.+)$")
SIGNAL_ID=re.compile(r"((?:[A-Z]\d{2,3}-)?A\d{2,3}-M[123](?:~[a-zA-Z0-9_]+)?)")

def read_config(folder):
    try:
        cfg=json.loads((folder/"config.json").read_text())
    except (OSError,ValueError):
        return None
    return cfg if any(k.startswith("sync_") for k in cfg) else None

def run_name(folder,cfg):
    """Return the complete canonical ID and semantic axes for a saved run."""
    source=Path(str(cfg.get("sync_output",folder)))
    source_name=source.name or folder.name
    match=RUN_NAME.match(source_name)
    if not match:
        match=RUN_NAME.match(folder.name)
    if not match:
        raise ValueError(f"cannot read run identity from {folder} (config output {source_name})")
    setting,seed,rest=match["setting"],int(match["seed"]),match["rest"]
    signal_match=SIGNAL_ID.search(rest)
    legacy_selector=signal_match.group(1) if signal_match else None
    dimensions={
        "signal_name":"none","signal_key":"none","legacy_signal_family_id":"none",
        "descriptor_mode":"not-applicable","reference_mode":"not-applicable",
        "comparison_operator":"not-applicable","signal_operator_pair":"not-applicable",
        "selection_baseline":"not-applicable","selection_policy":cfg.get("sync_policy","unknown"),
        "selector_variant":"base","legacy_selector_id":legacy_selector or "none",
    }
    if legacy_selector:
        selector=canonical_selector(legacy_selector)
        # Build dimensions from the same resolved definition used for new jobs.
        from research_methodologies import resolve_selector
        entry=resolve_selector(legacy_selector)
        if entry is None:raise ValueError(f"unresolved legacy selector {legacy_selector} in {folder}")
        dimensions=selector_dimensions(legacy_selector,entry["signal"],entry["method"],entry["policy"],entry["flags"])
    else:
        selector="selection-"+_slug(rest)
        if "B-RANDOM" in rest:
            dimensions.update(selection_baseline="random",selection_policy="random")
            selector="selection-random"
        elif "B-FULL" in rest:
            dimensions.update(selection_baseline="full",selection_policy="full")
            selector="selection-full"
        else:
            dimensions.update(selection_baseline=_slug(cfg.get("sync_utility","none")),selection_policy=cfg.get("sync_policy","unknown"))

    # Matched controls retain the source selector explicitly in their semantic ID.
    control=""
    if "B-BYTES" in rest or "matched-byte" in rest.lower():control="matched-bytes"
    elif "B-COUNT" in rest or "matched-count" in rest.lower():control="matched-count"
    if control:
        source_selector=selector
        source_key=f"{dimensions.get('signal_operator_pair','unknown')}__reference-{dimensions.get('reference_mode','unknown')}"
        selector=f"selection-random__control-{control}__source-{source_key}"
        dimensions.update(selection_baseline="random",selection_policy="random",selector_variant=f"control-{control}",source_selector_name=source_selector)

    # Utility and named control variants are carried by the old descriptive suffix.
    if not legacy_selector:
        dimensions["canonical_selector_name"]=selector
    else:
        dimensions["canonical_selector_name"]=selector

    clients=int(cfg.get("num_clients",cfg.get("K",0)))
    if not clients:raise ValueError(f"missing client population in {folder}")
    threshold_match=re.search(r"(?:^|-)t(\d+)(?:-|$)",rest)
    mode="threshold" if threshold_match else str(cfg.get("sync_mode","fixed"))
    k=int(cfg.get("sync_k",clients))
    parts=[f"setting-{_slug(setting)}",f"seed-{seed}",f"clients-{clients}",f"mode-{_slug(mode)}"]
    if mode=="threshold":parts.append(f"threshold-{int(threshold_match.group(1)) if threshold_match else round(float(cfg.get('sync_threshold',0))*100)}pct")
    else:parts.append(f"k-{k}")
    start="fresh-start" if cfg.get("sync_fresh_start") else "retained-start"
    parts.append(start)
    budget=float(cfg.get("sync_utility_budget",0) or 0)
    budget_match=re.search(r"(?:^|-)b(\d+)(?:-|$)",rest)
    if budget>0:parts.append(f"communication-budget-{round(budget*100)}pct")
    elif budget_match:parts.append(f"communication-budget-{budget_match.group(1)}pct")
    parts.append(selector)
    lr_match=re.search(r"(?:^|-)LR([0-9.]+)(?:-|$)",rest)
    if lr_match:parts.append(f"learning-rate-{lr_match.group(1)}")
    if not legacy_selector and "B-" not in rest:
        parts.append(f"policy-{_slug(cfg.get('sync_policy','unknown'))}")
        utility=cfg.get("sync_utility")
        if utility and utility!="off":parts.append(f"utility-{_slug(utility)}")
        # Preserve the actual strategy profile label as an auditable variant.
        label=re.sub(r"^(?:fixed|fresh|stale|delta)-?","",rest)
        if label and label not in ("random","full"):
            parts.append(f"variant-{_slug(label)}")
    if "delta" in rest:parts.append("aggregation-delta")
    archive=re.search(r"\.archived-(.+)$",folder.name)
    if archive:parts.append(f"archive-{_slug(archive.group(1))}")
    if folder.name.startswith("preserved-local-output"):
        attempt=folder.parent.name
        copy=re.sub(r"^preserved-local-output-?","",folder.name)
        suffix=f"__copy-{_slug(copy)[:16]}" if copy else ""
        parts.append(f"attempt-{_slug(attempt)}{suffix}")
    result="__".join(parts)
    if len(result.encode("utf-8"))>254:
        raise ValueError(f"canonical basename too long ({len(result.encode('utf-8'))} bytes): {folder}")
    dimensions.update(setting_id=setting,seed=seed,clients=clients,selection_mode=mode,k=k,
                      start_mode=start,communication_budget=budget or None,
                      legacy_experiment_id=folder.name,canonical_experiment_id=result)
    return result,dimensions

def plan():
    rows=[]
    for path in sorted((ROOT/"research_results").rglob("config.json")):
        folder=path.parent;cfg=read_config(folder)
        if cfg is None:continue
        if (folder/"canonical_naming.json").is_file():continue
        # A preserved attempt output is an independent copy; include its attempt suffix.
        canonical,axes=run_name(folder,cfg)
        target=folder.with_name(canonical)
        rows.append({"old":str(folder.relative_to(ROOT)),"new":str(target.relative_to(ROOT)),"axes":axes,
                     "config_sha256":__import__("hashlib").sha256(path.read_bytes()).hexdigest()})
    targets=[r["new"] for r in rows]
    if len(targets)!=len(set(targets)):
        duplicates=sorted(x for x in set(targets) if targets.count(x)>1)
        raise ValueError("canonical path collisions: "+", ".join(duplicates[:10]))
    for row in rows:
        old,new=ROOT/row["old"],ROOT/row["new"]
        if new.exists() and new!=old:
            raise ValueError(f"canonical destination already exists: {new}")
        if not old.is_dir() or old.is_symlink():
            raise ValueError(f"run source is not a real directory: {old}")
    return rows

def apply(rows):
    moved=[]
    try:
        for row in rows:
            old,new=ROOT/row["old"],ROOT/row["new"]
            old.rename(new)
            (new/"canonical_naming.json").write_text(json.dumps({"schema":1,**row["axes"],"legacy_path":row["old"],"canonical_path":row["new"],"config_sha256":row["config_sha256"]},indent=2,sort_keys=True)+"\n")
            old.symlink_to(new.name,target_is_directory=True)
            moved.append((old,new))
    except Exception:
        for old,new in reversed(moved):
            if old.is_symlink():old.unlink()
            sidecar=new/"canonical_naming.json"
            if sidecar.exists():sidecar.unlink()
            if new.exists():new.rename(old)
        raise
    manifest=ROOT/"docs"/"CANONICAL_RUN_NAME_MAP.jsonl"
    manifest.write_text("".join(json.dumps({k:v for k,v in row.items() if k!="axes"}|{"axes":row["axes"]},sort_keys=True)+"\n" for row in rows))
    # The tracked compact ledger is a historical source-bound ledger. Preserve
    # its hashed IDs and source commit while making semantic IDs and paths
    # canonical; old semantic IDs and paths remain explicit aliases.
    ledger=ROOT/"experiments"/"job_ledger.jsonl"
    if ledger.is_file():
        jobs=[json.loads(line) for line in ledger.read_text().splitlines() if line.strip()]
        by_old={row["old"]:row for row in rows}
        replacements={str(ROOT/row["old"]):str(ROOT/row["new"]) for row in rows}
        semantic={Path(row["old"]).name:Path(row["new"]).name for row in rows}
        for job in jobs:
            chosen=next((row for row in rows if any(str(ROOT/row["old"]) in str(path) for path in job.get("artifacts",[]))),None)
            if chosen and job.get("kind")=="train":
                old_id=job.get("semantic_id")
                new_id=Path(chosen["new"]).name
                job["legacy_semantic_id"]=old_id
                job["semantic_id"]=new_id
                cfg=job.setdefault("config",{})
                cfg.update({"legacy_experiment_id":old_id,"experiment_id":new_id,**chosen["axes"]})
                cfg["selector_id"]=chosen["axes"].get("canonical_selector_name",new_id)
            cfg=job.get("config",{})
            if isinstance(cfg.get("expected_ids"),list):
                cfg["legacy_expected_ids"]=cfg["expected_ids"]
                cfg["expected_ids"]=[semantic.get(value,value) for value in cfg["expected_ids"]]
            for field in ("artifacts","command"):
                if field in job:
                    job[field]=[next((value.replace(old,new) for old,new in replacements.items() if old in value),value) if isinstance(value,str) else value for value in job[field]]
        tmp=ledger.with_suffix(".jsonl.tmp")
        tmp.write_text("".join(json.dumps(job,sort_keys=True)+"\n" for job in jobs))
        tmp.replace(ledger)
    return manifest

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--apply",action="store_true",help="rename all saved sync-result directories; retain old names as symlinks")
    p.add_argument("--manifest",type=Path)
    a=p.parse_args()
    rows=plan()
    if a.manifest:
        a.manifest.parent.mkdir(parents=True,exist_ok=True)
        a.manifest.write_text("".join(json.dumps(row,sort_keys=True)+"\n" for row in rows))
    if a.apply:
        print(apply(rows))
    else:
        print(json.dumps({"runs":len(rows),"canonical_names":len({r['new'] for r in rows}),"dry_run":True},indent=2))

if __name__=="__main__":main()
