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
    def test_threshold_minimum_cover(self):
        ids=(0,1,2);reports={i:report(i,40+10*i) for i in ids}
        self.assertEqual(central_peer_select(ids,{},(),reports,Fraction(1,10)),(1,))
    def test_missing_report_not_reconstructed(self):
        c=Controller(args("peer",sync_peer_loss=1.),range(3))
        reports={i:report(i,50) for i in range(3)}
        c.decide(0,reports)
        self.assertEqual(c.m3_view,{i:None for i in range(3)})
        self.assertEqual(len([e for e in c.transport.events if e["kind"]=="M3_STAT_REPORT"]),3)
