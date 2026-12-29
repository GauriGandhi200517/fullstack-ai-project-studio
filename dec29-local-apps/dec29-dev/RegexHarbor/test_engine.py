import unittest
from engine import analyze
class Tests(unittest.TestCase):
 def test_sample(self):self.assertEqual(analyze({"pattern":r"ERR-\d\d\d","text":"ERR-404 ERR-200"})["rows"],[[0,7,"ERR-404"],[8,15,"ERR-200"]])
 def test_anchors(self):self.assertEqual(analyze({"pattern":"^A[0-9]$","text":"A9"})["rows"],[[0,2,"A9"]])
 def test_no_match(self):self.assertEqual(analyze({"pattern":"^abc","text":"xabc"})["rows"],[])
 def test_utf8_offsets(self):self.assertEqual(analyze({"pattern":"X","text":"éX"})["rows"],[[1,2,"X"]])
 def test_no_backtracking(self):
  for x in ["(a+)+","a*","a|b",r"\1","[z-a]","[", "^$"]:
   with self.assertRaises(ValueError):analyze({"pattern":x,"text":"aaaa"})
 def test_bounds(self):
  with self.assertRaises(ValueError):analyze({"pattern":"x","text":"x"*5001})
 def test_cap(self):self.assertEqual(len(analyze({"pattern":"x","text":"x"*1000})["rows"]),150)
