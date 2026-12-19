"""Metrics for the matched CIFAR-100 Class-IL and Domain-IL protocols."""
from __future__ import annotations

import json
from pathlib import Path
import numpy as np


def _class_accuracy(rows, classes=100):
    correct=np.zeros(classes,dtype=np.int64);count=np.zeros(classes,dtype=np.int64)
    for row in rows:
        c=np.asarray(row["class_correct"],dtype=np.int64)
        n=np.asarray(row["class_counts"],dtype=np.int64)
        if len(c)!=classes or len(n)!=classes: raise ValueError("metric class width mismatch")
        correct+=c;count+=n
    values=np.divide(correct,count,out=np.full(classes,np.nan),where=count>0)
    return values,count,correct


def final_accuracy_metrics(rows, classes=100):
    values,count,correct=_class_accuracy(rows,classes)
    seen=np.flatnonzero(count>0)
    first=np.arange(min(20,classes));first=first[count[first]>0]
    if not len(seen) or not len(first): raise ValueError("empty final evaluation support")
    return {"AA":float(np.nanmean(values[seen])),
            "AA1":float(np.nanmean(values[first])),
            "LCA":float(np.nanmin(values[seen])),
            "class_accuracy":values.tolist(),"class_counts":count.tolist(),
            "class_correct":correct.tolist()}


def summarize(metrics, rounds_per_task, protocol, output: Path | None = None):
    final_round=max(int(r["round"]) for r in metrics)
    final=[r for r in metrics if int(r["round"])==final_round]
    acc=final_accuracy_metrics(final)
    detail=[];forget=[];first_forget=[]
    for task in range(4):
        end_round=(task+1)*rounds_per_task-1
        start=[r for r in metrics if int(r["round"])==end_round and int(r["task"])==task]
        finish=[r for r in final if int(r["task"])==task]
        if len(start)!=1 or len(finish)!=1: raise ValueError(f"missing task boundary metrics for task {task}")
        start_a,_,_=_class_accuracy(start);finish_a,counts,_=_class_accuracy(finish)
        seen=np.flatnonzero(counts>0)
        delta=start_a[seen]-finish_a[seen]  # signed: negative is backward transfer
        if not len(delta): raise ValueError("empty forgetting support")
        value=float(np.mean(delta));forget.extend(delta.tolist())
        if task==0:first_forget.extend(delta.tolist())
        detail.append({"task_or_domain":task,"task_end_round":end_round,
                       "class_ids":seen.tolist(),
                       "task_end_class_accuracy":start_a[seen].tolist(),
                       "final_class_accuracy":finish_a[seen].tolist(),
                       "signed_forgetting_by_class":delta.tolist(),
                       "average_forgetting":value})
    result={"average_accuracy":acc["AA"],"first_task_average_accuracy":acc["AA1"],
            "lowest_class_accuracy":acc["LCA"],
            "average_forgetting":float(np.mean(forget)),
            "first_task_forgetting":float(np.mean(first_forget)),
            "forgetting_convention":"task-end accuracy minus final accuracy; signed; negative indicates backward transfer",
            "protocol":protocol,"task_or_domain_metrics":detail,
            "final_class_accuracy":acc["class_accuracy"],
            "final_class_counts":acc["class_counts"],
            "final_class_correct":acc["class_correct"]}
    if protocol.startswith("domain_"):
        cells=[]
        for row in final:
            values,counts,_=_class_accuracy([row])
            cells.extend(values[counts>0].tolist())
        result["lowest_class_domain_accuracy"]=float(np.min(cells))
    if output is not None:
        path=Path(output);path.write_text(json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+"\n")
    return result
