"""Portable ridge calibration from fresh M2 development trajectories.
Split by setting and trajectory. No test metrics or privileged features.
The calibration error is an empirical held-setting residual, not coverage.
"""
import json,math
from pathlib import Path
import numpy as np

FEATURES=("intercept","analytical_score","risk","retention_ok","fraction_selected","round_progress")
MODEL_KINDS=("ridge","huber","quadratic_ridge","lower_quantile","pairwise_rank")

def quantile_coef(X,y,tau=.2):
    """Exact regularized pinball fit via a linear program.

    y-Xb=u-v; u,v>=0. Coefficients use positive-minus-negative
    components. Intercept is unpenalized, L1 strength fixed at .01.
    """
    from scipy.optimize import linprog
    n,d=X.shape
    from scipy.sparse import eye,hstack,csr_matrix
    eq=hstack([csr_matrix(X),csr_matrix(-X),eye(n,format="csr"),-eye(n,format="csr")],format="csr")
    penalty=np.full(d,.01);penalty[0]=0.
    result=linprog(np.r_[penalty,penalty,np.full(n,tau/n),np.full(n,(1-tau)/n)],
                   A_eq=eq,b_eq=y,bounds=(0,None),method="highs")
    if not result.success:raise ValueError("pinball optimizer failed: "+str(result.message))
    return result.x[:d]-result.x[d:2*d]

def rank_coef(X,y,train):
    """Pairwise logistic ranking on same-trajectory/round/budget safe sets.

    A positive affine calibration on training-only targets maps the ranking
    score to utility units for the existing gate and residual diagnostics.
    """
    from itertools import combinations
    from scipy.optimize import minimize
    groups={}
    for i,row in enumerate(train):
        groups.setdefault((row["group"],row["round"],len(row["subset"])),[]).append(i)
    diffs=[];weights=[]
    for ids in groups.values():
        ids=[i for i in ids if train[i]["features"][3]>0] or ids
        pairs=[(i,j) if y[i]>y[j] else (j,i) for i,j in combinations(ids,2) if abs(y[i]-y[j])>1e-10]
        for i,j in pairs:
            diffs.append(X[i,1:]-X[j,1:]);weights.append(1/len(pairs))
    if not diffs:raise ValueError("no unequal matched ranking targets")
    D=np.asarray(diffs);w=np.asarray(weights);w/=w.sum()
    def objective(b):
        from scipy.special import expit
        z=D@b
        return float(w@np.logaddexp(0,-z)+.01*(b@b)/2),-(D.T@(w*expit(-z)))+.01*b
    opt=minimize(objective,np.zeros(X.shape[1]-1),jac=True,method="L-BFGS-B")
    if not opt.success or not np.isfinite(opt.x).all():raise ValueError("pairwise optimizer failed")
    score=X[:,1:]@opt.x
    var=float(np.var(score));scale=max(0.,float(np.mean((score-score.mean())*(y-y.mean())))/var) if var>1e-12 else 0.
    return np.r_[y.mean()-scale*score.mean(),scale*opt.x]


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
    if kind=="lower_quantile":coef=quantile_coef(X,y)
    if kind=="pairwise_rank":coef=rank_coef(X,y,train)
    model={"schema":1 if kind=="ridge" else 2,"features":list(FEATURES),"coef":coef.tolist()}
    if kind!="ridge":model.update(kind=kind,center=center.tolist(),scale=scale.tolist())
    if kind=="huber":model["huber_delta"]=float(delta)
    if kind=="lower_quantile":model["target_quantile"]=.2
    if kind=="pairwise_rank":model["ranking_semantics"]="matched same-size pairs; training-only nonnegative affine calibration"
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
