"""Offline exact-equivalence checks on a verified ResNet-18 checkpoint.

Reserved public images only. Copied eval models. No training or selection
changes; no test labels used. Known gauge and channel permutations are
applied only within the Conv-BN-ReLU-Conv path of BasicBlock.
"""
import argparse,copy,hashlib,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"system"))
def sha(path):
    h=hashlib.sha256()
    with open(path,"rb") as f:
        for x in iter(lambda:f.read(1048576),b""):h.update(x)
    return h.hexdigest()

def apply_equivalence(block,mode):
    import torch
    n=block.conv1.out_channels;device=block.conv1.weight.device
    order=torch.arange(n-1,-1,-1,device=device)
    scale=torch.linspace(.5,2.,n,device=device)
    with torch.no_grad():
        if mode in ("permutation","permutation_and_scale"):
            block.conv1.weight.copy_(block.conv1.weight[order])
            for name in ("weight","bias","running_mean","running_var"):
                v=getattr(block.bn1,name);v.copy_(v[order])
            block.conv2.weight.copy_(block.conv2.weight[:,order])
        if mode in ("scale","permutation_and_scale","uncompensated_scale"):
            block.bn1.weight.mul_(scale);block.bn1.bias.mul_(scale)
            if mode!="uncompensated_scale":block.conv2.weight.div_(scale[None,:,None,None])
    return order if mode in ("permutation","permutation_and_scale") else torch.arange(n,device=device)

def compare(model,probes):
    import torch
    from flcore.sync.extra_signals import features
    from flcore.sync.research_remaining import canonical,relative
    model=model.eval();out=[]
    with torch.no_grad():
        base=[(model(x,k),features(model,x,4)) for k,x in probes]
        for mode in ("scale","permutation","permutation_and_scale","uncompensated_scale"):
            v=copy.deepcopy(model).eval();raw=[];canon=[];unaligned=[]
            for layer in ("layer1","layer4"):
                a=getattr(model,layer)[-1];b=getattr(v,layer)[-1]
                order=apply_equivalence(b,mode);inv=order.argsort()
                x,y=canonical(a);u,w=canonical(b)
                raw.append(float(relative(a.conv2.weight,b.conv2.weight)))
                unaligned.append(float((relative(x,u)+relative(y,w))/2))
                canon.append(float((relative(x,u[inv])+relative(y,w[:,inv]))/2))
            tasks=[]
            for (k,x),(p,h) in zip(probes,base):
                q=v(x,k);g=features(v,x,4)
                error=float((p-q).abs().max())
                equal=bool(torch.allclose(p,q,rtol=2e-4,atol=2e-5) and torch.allclose(h,g,rtol=2e-4,atol=2e-5))
                if mode!="uncompensated_scale" and not equal:raise ValueError("equivalence control failed")
                tasks.append({"task":k,"examples":len(x),"max_logit_error":error,"feature_relative_drift":float(relative(h,g)),"prediction_agreement":float((p.argmax(1)==q.argmax(1)).float().mean()),"equivalent_at_tolerance":equal})
            out.append({"mode":mode,"raw_conv2_relative_drift":sum(raw)/len(raw),"canonical_unaligned_relative_drift":sum(unaligned)/len(unaligned),"canonical_known_aligned_relative_drift":sum(canon)/len(canon),"tasks":tasks})
    return out

def evaluate(checkpoint,data):
    import torch
    from flcore.trainmodel.resnet import ResNet18_dpp
    torch.set_num_threads(1);checkpoint=Path(checkpoint);data=Path(data)
    manifest=json.loads((data/"manifest.json").read_text());receipt=json.loads((data/"validation_receipt.json").read_text())
    if not receipt["valid"] or receipt["manifest_id"]!=manifest["manifest_id"] or manifest["tasks"]!=5 or manifest["classes_per_task"]!=20:raise ValueError("validated CIFAR100 Task-IL source required")
    model=ResNet18_dpp(5,20);model.load_state_dict(torch.load(checkpoint,map_location="cpu",weights_only=True));probes=[];hashes={}
    for k in range(5):
        name=f"task_{k}/public_probe/0.npz";path=data/name;digest=sha(path)
        if digest!=manifest["shards"][name]:raise ValueError("public probe hash mismatch")
        hashes[name]=digest
        with np.load(path,allow_pickle=True) as f:
            z=f["data"].item();x=torch.from_numpy(z["x"][:8]).float()
        if not len(x):raise ValueError("missing public anchors")
        probes.append((k,x))
    return {"schema":1,"checkpoint_sha256":sha(checkpoint),"manifest_id":manifest["manifest_id"],"probe_hashes":hashes,"controls":compare(model,probes),"semantics":"Offline function-preserving reparameterization on copied eval-mode trained ResNet18; known alignment only; no inference or selection changes."}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--checkpoint",required=True);p.add_argument("--data",required=True);p.add_argument("--output",required=True);a=p.parse_args()
    out=Path(a.output);out.parent.mkdir(parents=True,exist_ok=True);tmp=out.with_suffix(".tmp")
    tmp.write_text(json.dumps(evaluate(a.checkpoint,a.data),indent=2,allow_nan=False)+"\n");tmp.replace(out)
