import unittest
from logic import analyze

BASE={"states":"Idle\nReady\nDone\nOrphan","start":"Idle","transitions":"Idle | go | Ready\nReady | finish | Done","events":"go\nfinish"}
class Logic(unittest.TestCase):
    def test_trace_and_reachability(self):
        r=analyze(BASE); self.assertEqual(r["final"],"Done"); self.assertTrue(r["accepted"]); self.assertEqual(r["unreachable"],["Orphan"]); self.assertEqual(r["reachable"],3)
    def test_reject_invalid_event(self):
        r=analyze(dict(BASE,events="go\nunknown\nfinish")); self.assertFalse(r["accepted"]); self.assertEqual(r["final"],"Ready"); self.assertEqual(len(r["trace"]),2)
    def test_duplicate_transition(self):
        with self.assertRaises(ValueError): analyze(dict(BASE,transitions="Idle | go | Ready\nIdle | go | Done"))
    def test_unknown_state(self):
        with self.assertRaises(ValueError): analyze(dict(BASE,transitions="Idle | go | Missing"))
    def test_empty_events(self):
        self.assertEqual(analyze(dict(BASE,events=""))["final"],"Idle")
    def test_duplicate_states(self):
        with self.assertRaises(ValueError): analyze(dict(BASE,states="Idle\nIdle"))
