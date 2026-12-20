import argparse
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "system")]
from flcore.sync.config import add_arguments
from flcore.trainmodel.resnet import ResNet18_dpp, ResNet18_incremental
from flcore.sync.offline_probes import capture, make_extractors
from analyze_incremental_offline import analyze


class OfflineReplayTests(unittest.TestCase):
    def test_all_offline_jobs_on_synthetic_control_traces(self):
        self.addCleanup(torch.set_num_threads, torch.get_num_threads())
        self.addCleanup(torch.random.set_rng_state, torch.random.get_rng_state())
        torch.set_num_threads(1)
        torch.manual_seed(42)
        parser=argparse.ArgumentParser()
        add_arguments(parser)
        operators={"A33":["derivative_functional","functional","sobolev_path"],"A93":["derivative_functional","functional","sobolev_path"],"A144":["bray_curtis","canberra"]}
        passed=0
        for protocol in (None,"class_il","domain_permuted","domain_rotated"):
            classes=2 if protocol is None else 20 if protocol=="class_il" else 100
            model=ResNet18_dpp(num_tasks=1,num_classes_per_task=classes) if protocol is None else ResNet18_incremental(initial_classes=classes,num_classes=100,grow_by=classes)
            cli=["--sync-offline-probes","--sync-policy","random","--sync-min-observation","8","--sync-observation-size","12","--sync-sketch-dim","4"]
            if protocol:cli+=["--sync-incremental-protocol",protocol]
            args=parser.parse_args(cli)
            args.seed=42;args.tasks=1;args.global_rounds=6;args.num_clients=10
            args.device="cpu";args.dataset_manifest=None
            data=[(torch.randn(3,16,16),torch.tensor(i%2)) for i in range(12)]
            client=SimpleNamespace(id=0,device=torch.device("cpu"),model=model,classes_per_task=classes,num_tasks=1,
                task_memories={},batch_size=4,current_samples=len(data),memory_size=16,signal_history={},memory_rounds={})
            extractors=make_extractors(args)
            model_state={key: value.clone() for key,value in model.state_dict().items()}
            rng_state=torch.random.get_rng_state()
            samples=[]
            for r in range(7):
                evidence=capture(extractors,client,data,0,r,r)
                reports={}
                for i in range(10):
                    reports[i]={name:{**item,"report":{**item["report"],"client":i} if item["report"] is not None else None}
                                for name,item in evidence.items()}
                samples.append(reports)
            self.assertTrue(torch.equal(rng_state, torch.random.get_rng_state()))
            self.assertTrue(all(torch.equal(value, model_state[key])
                                for key, value in model.state_dict().items()))
            with tempfile.TemporaryDirectory() as folder:
                root=Path(folder);source=root/"rounds.jsonl"
                for k in (3,5,7):
                    args.sync_k=k
                    (root/"config.json").write_text(json.dumps(vars(args)))
                    with source.open("w") as handle:
                        for r,reports in enumerate(samples):
                            selected=list(range(10)) if r==0 else [(r+i)%10 for i in range(k)]
                            row=dict(round=r,task=0,available=list(range(10)),offline_reports=reports,
                                selected=selected,accepted=selected,downloaded=selected,uploaded=selected,version=r+1)
                            handle.write(json.dumps(row,allow_nan=False)+"\n")
                    for signal,ops in operators.items():
                        for operator in ops:
                            for policy in ("own","server","peer"):
                                result=analyze(source,signal,operator,policy,k)
                                self.assertEqual(len(result["rounds"]), 7)
                                self.assertEqual(result["rounds"][-1]["reports"], 10)
                                json.dumps(result,allow_nan=False)
                                passed+=1
        self.assertEqual(passed, 288)
