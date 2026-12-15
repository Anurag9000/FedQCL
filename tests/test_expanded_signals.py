"""Every expanded extractor and its shared policy/wire contract."""
import copy,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"system"),str(ROOT/"scripts")]
from flcore.sync.expanded_registry import KINDS,NATIVE
from core_suite import read_core_signal_entries
class ExpandedInventory(unittest.TestCase):
    def test_inventory(self):
        rows=read_core_signal_entries(True)
        self.assertEqual(len(rows),665)
        self.assertEqual(len({x["id"] for x in rows}),665)
        for kind in KINDS:
            found=[x for x in rows if x["flags"][1]==kind]
            self.assertEqual({x["method"] for x in found},{"M1","M2","M3","M12","M13","M23","M123"})
            self.assertTrue(all(("--sync-native-space" in x["flags"])==(kind in NATIVE) for x in found))
    def test_extract_and_pool(self):
        try:import torch
        except ImportError:self.skipTest("requires torch")
        from types import SimpleNamespace
        from flcore.trainmodel.resnet import ResNet18_dpp
        from flcore.sync.signals import SignalExtractor
        from flcore.sync.policies import distance,pooled,central_peer_select
        from dataclasses import replace,asdict
        from flcore.sync.wire import pack,unpack
        from flcore.sync.protocol import Controller,M3_POLICIES
        from test_sync_policies import args as policy_args
        torch.set_num_threads(1);torch.manual_seed(7)
        model=ResNet18_dpp(num_tasks=2,num_classes_per_task=2)
        data=[(torch.randn(3,8,8),torch.tensor(i%2)) for i in range(8)]
        c=SimpleNamespace(id=0,device=torch.device("cpu"),model=model,classes_per_task=2,
            num_tasks=2,task_memories={0:data},batch_size=4,current_samples=8,memory_size=8,
            signal_history={},memory_rounds={0:0})
        state={k:v.clone() for k,v in model.state_dict().items()}
        for kind in KINDS:
            with self.subTest(kind=kind):
                c.signal_history={}
                args=SimpleNamespace(sync_signal=kind,sync_sketch_dim=8,seed=7,device="cpu",
                    sync_observation_size=8,sync_min_observation=1,sync_native_space=True,sync_history=5)
                ex=SignalExtractor(args,copy.deepcopy(model));ex.tier_a_anchor_ready=True
                for r in range(3 if kind.endswith(("temporal_trajectory","temporal_dependence","drift_path")) else 1):
                    a,cost=ex.before(c,data,None,1,r,0)
                self.assertIsNotNone(a);self.assertTrue(a.valid())
                b=replace(a,client=1)
                self.assertAlmostEqual(distance(a,b),0.,places=7)
                self.assertTrue(pooled([a,b],a).valid())
                self.assertEqual(len(central_peer_select([0,1],{0:0,1:0},(),{0:a,1:b},.1,1)),1)
                self.assertEqual(unpack(pack(asdict(a)))["counts"],list(a.counts))
                # Every extractor, all seven mechanism paths, both fixed and
                # threshold admission. Identity evidence + missing report
                # exercise conservative unknown handling and wire round trip.
                for policy in ("own","server","peer","combined12","combined13","combined23","combined123"):
                    for mode in ("fixed","threshold"):
                        ctl=Controller(policy_args(policy,sync_mode=mode,sync_k=1,
                            sync_bank_reference="aggregate",sync_wire_format="binary"),(0,1))
                        initial={0:replace(a,client=0,round=0),1:replace(a,client=1,round=0)}
                        self.assertEqual(ctl.decide(0,initial),(0,1))
                        ctl.complete(0,initial,(0,1),(0,1))
                        next_reports={0:replace(a,client=0,round=1),1:None}
                        selected=ctl.decide(1,next_reports)
                        self.assertIn(1,selected)
                        if mode=="fixed":self.assertEqual(selected,(1,))
                        ctl.complete(1,next_reports,selected,selected)
                        if policy in M3_POLICIES:
                            self.assertEqual(sum(e["kind"]=="M3_STAT_REPORT" for e in ctl.transport.events),4)
                            self.assertFalse(any(e["direction"]=="peer" for e in ctl.transport.events))
                self.assertTrue(all(torch.equal(v,model.state_dict()[k]) for k,v in state.items()))
if __name__=="__main__":unittest.main()
