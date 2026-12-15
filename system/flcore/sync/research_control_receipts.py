"""Pure schema checks for offline pre-decision control receipts."""
import math
def verify_forward(rounds,tasks,rpt):
    seen=[x for x in rounds if "forward_transfer_audit" in x]
    if [x["round"] for x in seen]!=list(range(0,tasks*rpt,rpt)):raise ValueError("forward audit schedule")
    for row in seen:
        q=row["forward_transfer_audit"]
        if q["round"]!=row["round"] or q["task"]!=row["task"] or min(q["adaptation_samples"],q["evaluation_samples"],q["step_batch"])<1 or not 0<q["learning_rate"]:raise ValueError("forward audit provenance")
        for mode in ("trained","scratch"):
            if [x["step"] for x in q[mode]]!=list(range(4)) or any(not 0<=x["accuracy"]<=1 or not math.isfinite(x["loss"]) or x["loss"]<0 for x in q[mode]):raise ValueError("forward audit scores")
    return True
def verify_complementarity(rounds,schedule,clients):
    seen=[x for x in rounds if "complementarity_audit" in x]
    if [x["round"] for x in seen]!=sorted(schedule):raise ValueError("co-measurement schedule")
    for row in seen:
        q=row["complementarity_audit"]
        if q["round"]!=row["round"] or q["task"]!=row["task"] or set(q["clients"])!=set(map(str,range(clients))) or len(q["feature_order"])!=8:raise ValueError("co-measurement provenance")
        for c in q["clients"].values():
            if c["source_round"]!=row["round"] or not 1<=c["samples"]<=32 or set(c["features"])!=set(q["feature_order"]) or not all(math.isfinite(v) for v in c["features"].values()):raise ValueError("invalid co-measurement")
    return True
