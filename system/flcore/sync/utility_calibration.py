"""Portable ridge calibration from fresh M2 development trajectories.
Split by setting and trajectory. No test metrics or privileged features.
The calibration error is an empirical held-setting residual, not coverage.
"""
import json,math
from pathlib import Path
import numpy as np

FEATURES=("intercept","analytical_score","risk","retention_ok","fraction_selected","round_progress")
MODEL_KINDS=("ridge","huber","quadratic_ridge")

def basis(features,kind,center,scale):
    x=np.asarray(features,dtype=float)
    if x.shape[-1]!=len(FEATURES) or not np.isfinite(x).all():raise ValueError("invalid utility features")
    if kind=="ridge":return x
    z=np.clip((x[...,1:]-np.asarray(center))/np.asarray(scale),-20.,20.)
    terms=[np.ones_like(z[...,:1]),z]
    if kind=="quadratic_ridge":
        terms.append(np.stack([z[...,i]*z[...,j] for i in range(z.shape[-1]) for j in range(i,z.shape[-1])],axis=-1))
    return np.concatenate(terms,axis=-1)

def predict(model,features):
    kind=model.get("kind","ridge")
    return float(basis(features,kind,model.get("center"),model.get("scale"))@np.asarray(model["coef"],dtype=float))


def load_model(path):
    model=json.loads(Path(path).read_text())
    kind=model.get("kind","ridge");schema=model.get("schema")
    if kind not in MODEL_KINDS or schema!=(1 if kind=="ridge" else 2) or model.get("features")!=list(FEATURES):
        raise ValueError("incompatible utility model")
    if kind!="ridge":
        for key in ("center","scale"):
            v=model[key]
            if len(v)!=len(FEATURES)-1 or not all(math.isfinite(x) for x in v) or (key=="scale" and min(v)<=0):raise ValueError("invalid model transform")
    size=len(FEATURES)+(15 if kind=="quadratic_ridge" else 0)
    if len(model["coef"])!=size or not all(math.isfinite(v) for v in model["coef"]) or not math.isfinite(model["calibration_error"]) or model["calibration_error"]<0 or type(model["qualified"]) is not bool:
        raise ValueError("incompatible utility model coefficients")
    return model

def records(root):
    root=Path(root);cfg=json.loads((root/"config.json").read_text())
    if cfg.get("sync_utility")!="server" or cfg.get("sync_utility_model") or not cfg.get("sync_fresh_start") or cfg["sync_eval_split"]!="validation":raise ValueError("not analytical validation development")
    decisions={x["round"]:x for x in map(json.loads,(root/"decisions.jsonl").read_text().splitlines())}
    cf=[json.loads(x) for x in (root/"counterfactuals.jsonl").read_text().splitlines()]
    out=[]
    for r in sorted({x["round"] for x in cf}):
        group=[x for x in cf if x["round"]==r];full=next(x for x in group if x["size"]==cfg["num_clients"])
        outcomes={tuple(x["subset"]):x for x in group}
        for x in decisions[r]["utility"]["candidates"]:
            y=outcomes.get(tuple(x["subset"]))
            if y is None:continue
            target=(full["current_loss"]-y["current_loss"])+(full["past_loss"] or 0.)-(y["past_loss"] or 0.)
            out.append({"group":str(root),"round":r,"subset":x["subset"],"features":x["features"],"target":target})
    return out

def fit(train,cal,kind="ridge"):
    if kind not in MODEL_KINDS:raise ValueError("unknown utility model")
    if not train or not cal or {x["group"] for x in train}&{x["group"] for x in cal}:raise ValueError("independent calibration groups required")
    raw=np.array([x["features"] for x in train]);y=np.array([x["target"] for x in train])
    if not np.isfinite(raw).all() or not np.isfinite(y).all() or raw.shape[1]!=len(FEATURES):raise ValueError("invalid calibration rows")
    center=raw[:,1:].mean(0);scale=np.maximum(raw[:,1:].std(0),1e-6)
    X=basis(raw,kind,center,scale)
    penalty=np.eye(X.shape[1]);penalty[0,0]=0.
    coef=np.linalg.solve(X.T@X+penalty,X.T@y)
    if kind=="huber":
        # Fixed training-only robust scale and IRLS objective.
        residual=y-X@coef
        delta=max(1e-6,1.345*1.4826*np.median(np.abs(residual-np.median(residual))))
        for _ in range(100):
            w=np.minimum(1.,delta/np.maximum(np.abs(y-X@coef),1e-12))
            nxt=np.linalg.solve((X.T*w)@X+penalty,X.T@(w*y))
            converged=np.linalg.norm(nxt-coef)<=1e-9*(1+np.linalg.norm(coef))
            coef=nxt
            if converged:break
    model={"schema":1 if kind=="ridge" else 2,"features":list(FEATURES),"coef":coef.tolist()}
    if kind!="ridge":model.update(kind=kind,center=center.tolist(),scale=scale.tolist())
    if kind=="huber":model["huber_delta"]=float(delta)
    by={}
    for x in cal:by.setdefault((x["group"],x["round"],len(x["subset"])),[]).append(x)
    gains=[];analytic=[];errors=[]
    for group in by.values():
        for x in group:
            if not math.isfinite(x["target"]):raise ValueError("nonfinite calibration target")
            errors.append(abs(predict(model,x["features"])-x["target"]))
        # New models are evaluated within the actual retention-safe candidate
        # set; retain original schema-1 qualification for source compatibility.
        if kind!="ridge":group=[x for x in group if x["features"][3]>0] or group
        if len(group)<2:continue
        avg=np.mean([x["target"] for x in group])
        gains.append(float(max(group,key=lambda x:predict(model,x["features"]))["target"]-avg))
        analytic.append(float(max(group,key=lambda x:x["features"][1])["target"]-avg))
    if not gains:raise ValueError("no matched calibration subsets")
    # Prespecified qualification: better than uniform same-size expectation
    # and no worse than the analytical ranking on the held setting.
    gain=float(np.mean(gains));baseline=float(np.mean(analytic))
    return {**model,"calibration_error":float(np.quantile(errors,.9)),
            "qualified":bool(gain>0 and gain>=baseline),"calibration_mean_gain":gain,"analytical_mean_gain":baseline,
            "calibration_checkpoints_by_size":len(gains),"training_rows":len(train),"calibration_rows":len(cal),
            "calibration_semantics":"held-setting empirical residual; not a calibrated confidence guarantee"}
