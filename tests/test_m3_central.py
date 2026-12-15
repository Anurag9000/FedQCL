import sys,unittest
from pathlib import Path
from itertools import combinations
from fractions import Fraction
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"system"))
from test_sync_policies import args,report
from flcore.sync.protocol import Controller,M3_PROTOCOL
from flcore.sync.policies import central_peer_select,peer_select

class CentralM3(unittest.TestCase):
    def test_linear_report_traffic_and_single_election(self):
        for n in (5,10,20):
            c=Controller(args("peer",sync_mode="fixed",sync_k=2,sync_charge_control=True),range(n))
            with patch("flcore.sync.protocol.central_peer_select",wraps=central_peer_select) as select:
                for r in range(2):
                    reports={i:report(i,20+i,r) for i in range(n)}
                    chosen=c.decide(r,reports);c.complete(r,reports,chosen,chosen)
                self.assertEqual(select.call_count,1)
            for r in range(2):
                events=[e for e in c.transport.events if e["round"]==r]
                self.assertEqual(sum(e["kind"]=="M3_STAT_REPORT" for e in events),n)
                self.assertTrue(all(e["receiver"]=="server" for e in events if e["kind"]=="M3_STAT_REPORT"))
                self.assertFalse(any(e["direction"]=="peer" or e["kind"]=="ELECTION_RESULT" for e in events))
                self.assertEqual(c.decisions[r]["m3_protocol"],M3_PROTOCOL)
    def test_exact_fixed_coalition_matches_previous_objective(self):
        ids=tuple(range(5));reports={i:report(i,20+10*i) for i in ids};reports[4]=None
        last={i:i for i in ids}
        for k in range(1,6):
            for objective in ("distance","coverage"):
                self.assertEqual(central_peer_select(ids,last,(0,),reports,Fraction(1,10),k,objective=objective),
                                 peer_select(ids,last,(0,),reports,Fraction(1,10),k,objective=objective))
    def test_incomparable_omissions_distinct_from_large_distance(self):
        # Candidate 0 covers one other with unknown evidence; candidate 1
        # covers all with a measured maximal dissimilarity. Prefer evidence.
        rs={i:report(i,20) for i in range(3)}
        byid={(0,1):None,(0,2):0.,(1,2):1.}
        def d(a,b):
            if a.client==b.client:return 0.
            return byid[tuple(sorted((a.client,b.client)))]
        with patch("flcore.sync.policies.distance",side_effect=d):
            for objective in ("distance","coverage","minimax","rms"):
                self.assertEqual(central_peer_select(tuple(rs),{},(),rs,.1,1,objective=objective),(2,))
    def test_threshold_matches_previous_age_order(self):
        ids=(0,1,2);reports={i:report(i,40+10*i) for i in ids}
        self.assertEqual(central_peer_select(ids,{},(),reports,Fraction(1,10)),(0,2))
        for due in ((),(1,)):
            self.assertEqual(central_peer_select(ids,{},due,reports,Fraction(1,10)),
                             peer_select(ids,{},due,reports,Fraction(1,10)))
    def test_missing_report_not_reconstructed(self):
        c=Controller(args("peer",sync_peer_loss=1.),range(3))
        reports={i:report(i,50) for i in range(3)}
        c.decide(0,reports)
        self.assertEqual(c.m3_view,{i:None for i in range(3)})
        self.assertEqual(len([e for e in c.transport.events if e["kind"]=="M3_STAT_REPORT"]),3)

    def test_utility_single_server_election(self):
        from types import SimpleNamespace
        from flcore.sync import utility
        for n in (5,10):
            c=Controller(args("peer",sync_utility="peer",sync_charge_control=True,sync_utility_budget=0.,sync_representative_beta=0.),range(n))
            c.utility_schema={"tensor_bytes":100}
            c.utility_reports={i:None for i in range(n)}
            with patch("flcore.sync.utility.choose",return_value=((0,1),{"reason":"utility"})) as choose:
                self.assertEqual(utility.decide(c,1,c.ids,{i:0 for i in c.ids},()),(0,1))
                choose.assert_called_once()
                self.assertEqual(choose.call_args.args[7],{i:None for i in c.ids})
            events=c.transport.events
            self.assertEqual(sum(e["kind"]=="M3_UTILITY_REPORT" for e in events),n)
            self.assertFalse(any(e["direction"]=="peer" or e["kind"] in ("UTILITY_CONTEXT","ELECTION_RESULT") for e in events))
