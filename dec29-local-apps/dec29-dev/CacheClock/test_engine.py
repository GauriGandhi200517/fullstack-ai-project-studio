import unittest
from engine import analyze
def run(seq,ttl=5,capacity=2):return analyze({"ttl":ttl,"capacity":capacity,"trace":[{"time_ms":t,"key":k} for t,k in seq]})
class Tests(unittest.TestCase):
 def test_hit(self):self.assertEqual(run([(0,"a"),(1,"a")])["metrics"][0]["value"],"50.0%")
 def test_boundary(self):self.assertEqual(run([(0,"a"),(5,"a")])["rows"][-1][2],"EXPIRED")
 def test_lru(self):self.assertEqual(run([(0,"a"),(1,"b"),(2,"a"),(3,"c")])["rows"][-1][3],"b")
 def test_no_refresh(self):self.assertEqual(run([(0,"a"),(4,"a"),(5,"a")])["rows"][-1][2],"EXPIRED")
 def test_unsorted(self):
  with self.assertRaises(ValueError):run([(2,"a"),(1,"a")])
 def test_bad_capacity(self):
  with self.assertRaises(ValueError):run([(1,"a")],capacity=0)
 def test_invalid(self):
  with self.assertRaises(ValueError):run([(0,"")])
