"""Regression checks on actual generated ledgers (CI builds both profiles)."""
import json,sys,unittest,subprocess,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from run_campaign import dependency_order
from core_suite import CORE_TASK_IL_IDS,read_core_signal_entries
class CoreLedgers(unittest.TestCase):
    def test_core_selection_spec(self):
        self.assertEqual(len(CORE_TASK_IL_IDS),22)
        self.assertEqual(len(set(CORE_TASK_IL_IDS)),22)
        self.assertEqual({x[:3] for x in CORE_TASK_IL_IDS},{f"E{i:02d}" for i in range(1,11)})
        self.assertNotIn("E10-02",CORE_TASK_IL_IDS)

    def test_generated_profiles(self):
        paths=[Path(os.environ.get("FEDQCL_TEST_LEDGER_ROOT",str(ROOT/"experiments")))/x for x in ("job_ledger.jsonl","job_ledger_extended.jsonl","task_il_core/job_ledger.jsonl","task_il_48/job_ledger.jsonl")]
        if not all(p.exists() for p in paths):self.skipTest("generate both ledger profiles first")
        ledgers=[[json.loads(l) for l in p.read_text().splitlines()] for p in paths]
        commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
        if any(j.get('source_commit')!=commit for jobs in ledgers for j in jobs):self.skipTest('stale generated ledger; regenerate at current commit')
        for jobs in ledgers:dependency_order(jobs)
        sync,extended,task,fulltask=ledgers
        train=lambda jobs:[j for j in jobs if j["kind"]=="train"]
        self.assertIn(len(train(sync)),(0,167,262))
        self.assertEqual(len(train(extended)),6180)
        self.assertEqual(len(train(task)),22)
        self.assertEqual(len(train(fulltask)),48)
        self.assertIn(len(sync),(54,222,318))
        self.assertTrue(all(j["config"]["controlled_stream"] and "--sync-windowed" in j["command"] and "--sync-counterfactual" in j["command"] for j in train(sync)))
        from compact_campaign import compact_ids
        self.assertTrue(all(j["config"]["training_seed"]==42 for j in train(sync)))
        self.assertEqual(len([j for j in sync if j["kind"]=="validate"]),25)
        self.assertTrue(all(("--sync-all-subsets" in j["command"])==(j["config"]["clients"]==5) for j in train(sync)))
        shortlist=next((j for j in sync if j["config"].get("scope")=="compact_shortlist"),None)
        if shortlist:self.assertEqual(len(shortlist["dependencies"]),167)
        if len(train(sync))==167:self.assertEqual({j["semantic_id"] for j in train(sync)},compact_ids(None))
        finalists={"M1":"A06-M1","M2":"A08-M2","M3":"A01-M3"}
        self.assertEqual(len(compact_ids(finalists)),240)
        # Full expansion is exercised in test_compact_campaign.py.
        from compact_campaign import compact_cases
        self.assertEqual(len(compact_cases(finalists)),216)
        self.assertEqual(len({s for s,*_ in compact_cases(finalists)}),6)
        self.assertEqual({j["config"]["experiment_id"] for j in train(task)},set(CORE_TASK_IL_IDS))
        self.assertTrue(all(j["config"]["partition_seed"]==j["config"]["training_seed"] for j in train(sync)))
        self.assertTrue({j["id"] for j in train(task)}<={j["id"] for j in train(fulltask)})
        self.assertTrue(all(j["config"]["backbone"]=="fedavg_uniform_er_v1" for jobs in ledgers for j in train(jobs)))
        self.assertEqual(sum(j["kind"]=="analysis" for j in task),1)
        self.assertEqual(len(task[-1]["dependencies"]),22)
