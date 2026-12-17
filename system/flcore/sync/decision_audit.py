"""Offline causal replay of primary admission decisions from logged evidence.

No ground truth, private examples, model tensors or future observations are
used; delivered aggregate banks are read only after the corresponding round.
"""
import base64,json,math
from .wire import unpack
from .policies import (Report,distance,bank_score,threshold_value,due_clients,
                       novelty_admit,peer_select,central_peer_select,baseline_select,coverage)

def normal(x):
    return json.loads(json.dumps(x,sort_keys=True,allow_nan=False))
def report(x):
    if x is None:return None
    v=Report(**{k:tuple(x[k]) if k in ("labels","counts") else x[k] for k in Report.__dataclass_fields__})
    if "id" in x and x["id"]!=v.id:raise ValueError("report identity")
    return v
def verify_hybrid(config,rounds,decisions,events):
    """Replay the audited controller on logged pre-admission evidence only.

    Central hybrids reconstruct reference snapshots locally at the server.
    M12 must reproduce the actual transmitted bank and report envelopes.
    No model weights, training outcomes or future observations enter selection.
    """
    from types import SimpleNamespace
    from .protocol import Controller,M3_PROTOCOL,M3_POLICIES
    ids=tuple(range(config["num_clients"]))
    ctl=Controller(SimpleNamespace(**config),ids)
    if len(rounds)!=len(decisions):raise ValueError("hybrid decision count")
    relevant={"M3_STAT_REPORT","STAT_REPORT","BANK_AGGREGATE","BANK_DELTA","BANK_SNAPSHOT"}
    by_round={}
    for e in events:
        if e["kind"] in relevant:by_round.setdefault(e["round"],[]).append(e)
    for r,(row,d) in enumerate(zip(rounds,decisions)):
        if row["round"]!=r or d["round"]!=r or tuple(row["available"])!=ids or tuple(d["available"])!=ids:
            raise ValueError("hybrid roster/round")
        reports={int(i):report(x) for i,x in row["sampled_reports"].items()}
        if set(reports)!=set(ids):raise ValueError("incomplete hybrid observation roster")
        chosen=ctl.decide(r,reports,ids)
        replay=ctl.decisions[-1]
        for key in ("selected","due","scores","references","bank_versions","coverage","threshold","deadline_cap_violations"):
            if normal(replay[key])!=normal(d[key]):raise ValueError("hybrid causal replay mismatch: "+key)
        if config["sync_policy"] in M3_POLICIES and (row.get("m3_protocol")!=M3_PROTOCOL or d.get("m3_protocol")!=M3_PROTOCOL):
            raise ValueError("hybrid protocol version")
        if list(chosen)!=row["selected"] or list(chosen)!=row["accepted"] or row["accepted"]!=row["downloaded"]:
            raise ValueError("hybrid completion mismatch")
        ctl.ingest_uploads(r,reports,row["accepted"],row["uploaded"])
        if row["accepted"]:ctl.model_version+=1
        ctl.complete(r,reports,row["accepted"],row["downloaded"],row["uploaded"],ingested=True)
        if ctl.model_version!=row["version"] or ctl.model_version!=d["model_version"] or normal({i:ctl.local[i].last_sync for i in ids})!=normal(row["last_complete_sync"]):
            raise ValueError("hybrid causal completion state")
        def event_key(e):return (e["kind"],e["sender"],e["receiver"],e["phase"],e["encoded_envelope_b64"])
        actual=[event_key(e) for e in by_round.get(r,[])]
        expected=[event_key(e) for e in ctl.transport.events if e["kind"] in relevant]
        if actual!=expected:raise ValueError("hybrid report or reference transmission mismatch")
        ctl.transport.events.clear()
    return True

def verify_decisions(config,rounds,decisions,events):
    if config.get("sync_utility","off")!="off":
        from .utility import verify_decisions as verify_utility
        return verify_utility(config,rounds,decisions,events)
    if config["sync_policy"] in ("combined12","combined13","combined23","combined123"):
        return verify_hybrid(config,rounds,decisions,events)
    ids=tuple(range(config["num_clients"]));last={i:-1 for i in ids};references={i:None for i in ids}
    bank={i:() for i in ids};versions={i:0 for i in ids};model_version=0
    sequential_state={}
    shift_reference_state={}
    center_history={}
    by_round={}
    for e in events:
        if e["kind"] in ("BANK_AGGREGATE","PEER_STAT_REPORT"):
            by_round.setdefault(e["round"],[]).append(e)
    schedule=None
    if config.get("sync_count_schedule"):
        from pathlib import Path
        schedule=json.loads(Path(config["sync_count_schedule"]).read_text())
    central=config.get("sync_m3_protocol")=="central-coalition-v1"
    policy=config["sync_policy"];mode=config["sync_mode"];tau=threshold_value(config["sync_threshold"])
    if len(rounds)!=len(decisions):raise ValueError("decision count")
    for r,(row,d) in enumerate(zip(rounds,decisions)):
        if row["round"]!=r or d["round"]!=r or tuple(row["available"])!=ids or tuple(d["available"])!=ids:raise ValueError("decision roster/round")
        due=due_clients(ids,last,r,config["sync_max_skip"])
        k=None if mode=="threshold" else schedule[r] if schedule is not None else config["sync_k"]
        reports={int(i):report(x) for i,x in row["sampled_reports"].items()}
        if set(reports)!=set(ids):raise ValueError("incomplete observed roster")
        observed={i:x if x is not None and x.client==i and x.round==r and x.task==row["task"] and x.valid() else None for i,x in reports.items()}
        if central:
            if row.get("m3_protocol")!="central-coalition-v1" or d.get("m3_protocol")!="central-coalition-v1":raise ValueError("M3 protocol mismatch")
            messages=[e for e in events if e["round"]==r and e["kind"]=="M3_STAT_REPORT"]
            if sorted((e["sender"],e["receiver"]) for e in messages)!=[(i,"server") for i in ids] or any(e["phase"]!="observe" or not e["delivered"] for e in messages):raise ValueError("central M3 report roster")
            delivered={e["sender"]:report(unpack(base64.b64decode(e["encoded_envelope_b64"]))["payload"]) for e in messages}
            if delivered!=observed:raise ValueError("central M3 report differs from observation")
            observed=delivered
        scores={};refs={}
        if policy=="own":
            for i in ids:
                x=observed[i]
                shift_mode=config.get("sync_shift_reference","last_sync")
                multi=config.get("sync_shift_multivariate","off")
                if multi!="off":
                    from .shift_multivariate import observe
                    scores[i],refs[i]=observe(shift_reference_state.setdefault(i,{}),x,r,float(tau),multi,config.get("sync_shift_vector","magnitude"),config.get("sync_shift_projection","full"),config.get("sync_shift_fit_rounds",3))
                    continue
                if shift_mode!="last_sync":
                    from .shift_references import update
                    scores[i],refs[i]=update(shift_reference_state.setdefault(i,{}),x,r,shift_mode,float(tau))
                    continue
                ref=references[i] if x is not None else None
                scores[i]=distance(x,ref);refs[i]=ref.id if ref else None
        elif policy=="server":
            for i in ids:
                x=observed[i];scores[i],refs[i]=bank_score(x,bank[i],r,config["sync_bank_age"],config["sync_include_self"],"aggregate") if x else (None,None)
        shift_peer_mode=config.get("sync_shift_peer","relative");shift_diagnostics=None
        if shift_peer_mode!="relative":
            from .shift_peer import observe
            scores,refs,shift_diagnostics=observe(shift_reference_state,ids,observed,r,float(tau))
            if normal(shift_diagnostics)!=normal(d["shift_peer_diagnostics"]):raise ValueError("global shift diagnostics mismatch")
        if normal(refs)!=normal(d["references"]) or normal(versions)!=normal(d["bank_versions"]):raise ValueError("reference identity/version")
        filter_mode=config.get("sync_score_filter","instant")
        if filter_mode!="instant":
            from .sequential import update_scores
            raw={str(i):None if v is None else float(v) for i,v in scores.items()}
            if raw!=normal(d["raw_scores"]) or d["score_filter"]!=filter_mode or d.get("score_calibration","fixed")!=config.get("sync_score_calibration","fixed"):
                raise ValueError("recorded raw novelty differs from causal recomputation")
            filter_diagnostics={}
            scores=update_scores(sequential_state,scores,refs,r,row["task"],("server" if config.get("sync_shift_reference","last_sync")=="dual" else policy),filter_mode,
                config["sync_score_alpha"],config["sync_score_baseline"],config["sync_score_allowance"],config.get("seed",0),config.get("sync_score_calibration","fixed"),filter_diagnostics)
            if "score_filter_diagnostics" in d and normal(filter_diagnostics)!=normal(d["score_filter_diagnostics"]):
                raise ValueError("sequential history diagnostic mismatch")
        if "multivariate_diagnostics" in d:
            computed={i:shift_reference_state.get(i,{}).get("multivariate_diagnostic") for i in ids}
            recorded=d["multivariate_diagnostics"]
            # Older receipts counted warm-up observations as effective history
            # and had no reset/observed-streak fields. Reproduce that receipt
            # schema explicitly; never relax the comparison of current receipts.
            for i,v in computed.items():
                prior=recorded.get(str(i),recorded.get(i))
                if v is not None and isinstance(prior,dict) and "observed_streak" not in prior and "reset" not in prior:
                    computed[i]={**{k:x for k,x in v.items() if k not in ("observed_streak","reset")},"effective_history":v["observed_streak"]}
            if normal(computed)!=normal(recorded):raise ValueError("multivariate history diagnostic mismatch")
        scorelog={str(i):None if v is None else float(v) for i,v in scores.items()}
        if scorelog!=normal(d["scores"]):raise ValueError("recorded novelty differs from causal recomputation")
        if list(due)!=list(d["due"]) or float(tau)!=d["threshold"]:raise ValueError("due/threshold mismatch")
        if r==0:chosen=ids
        elif policy in ("own","server"):chosen=novelty_admit(ids,last,due,scores,tau,k)
        elif policy=="peer" and shift_peer_mode!="relative":
            from .shift_peer import choose
            chosen=choose(ids,last,due,observed,scores,shift_diagnostics,tau,k,shift_peer_mode)
        elif policy=="peer":chosen=(central_peer_select if central else peer_select)(ids,last,due,observed,tau,k,config["sync_peer_solver"],config["sync_peer_objective"],config["sync_coverage_weight"]!="equal")
        else:chosen=baseline_select(policy,ids,due,last,k,config["seed"],r)
        if list(chosen)!=list(row["selected"]) or list(chosen)!=list(d["selected"]):raise ValueError("causal selection mismatch")
        if [i for i in due if i not in chosen]!=list(d["deadline_cap_violations"]):raise ValueError("deadline record")
        if policy=="peer" and normal(coverage(ids,chosen,observed,tau))!=normal(d["coverage"]):raise ValueError("representative coverage mismatch")
        # Rebuild the accepted native geometry bank from delivered STAT_REPORT
        # payloads, not local observations that never reached the server.
        center_mode=config.get("sync_research_center","arithmetic")
        if center_mode in ("aitchison","geometry"):
            for e in events:
                if e["round"]==r and e["kind"]=="STAT_REPORT" and e["delivered"] and e["sender"] in row["accepted"]:
                    x=report(unpack(base64.b64decode(e["encoded_envelope_b64"]))["payload"])
                    if x is not None and x.valid():center_history[x.client,x.task]=x
            from .research_coalition import aitchison_center
            from .geometry_reference import geometric_center
            center=aitchison_center if center_mode=="aitchison" else geometric_center
            from .policies import evidence_round
            from dataclasses import replace
        for e in by_round.get(r,[]):
            payload=unpack(base64.b64decode(e["encoded_envelope_b64"]))["payload"]
            if e["kind"]=="PEER_STAT_REPORT":
                x=report(payload)
                if x!=observed[e["sender"]]:raise ValueError("peer delivery differs from observation")
            else:
                i=e["receiver"];bank[i]=tuple(report(x) for x in payload["records"]);versions[i]=payload["version"]
                if center_mode in ("aitchison","geometry"):
                    groups={}
                    for x in sorted(center_history.values(),key=lambda x:(x.client,x.task,x.round)):
                        if (not config["sync_include_self"] and x.client==i) or not 0<=r-evidence_round(x)<=config["sync_bank_age"]:continue
                        key=(x.task,x.labels,x.schema,x.kind,x.space,x.metric,x.histogram_distance)
                        groups.setdefault(key,[]).append(x)
                    expected=tuple(replace(center(v,v[0]),round=min(evidence_round(x) for x in v)) for v in groups.values())
                    if bank[i]!=expected:raise ValueError("geometry reference differs from accepted bank reconstruction")
        if list(row["accepted"])!=list(d["complete"]):raise ValueError("completion mismatch")
        if row["accepted"]:model_version+=1
        if row["version"]!=model_version or d["model_version"]!=model_version:raise ValueError("aggregate version")
        for i in d["complete"]:last[i]=r;references[i]=reports[i]
        if normal(last)!=normal(row["last_complete_sync"]):raise ValueError("last-sync state mismatch")
    return True
