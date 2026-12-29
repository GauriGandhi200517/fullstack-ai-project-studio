import unittest
from engine import analyze
def row(lic):return analyze({"packages":[{"name":"demo","version":"1","license":lic}]})["rows"][0]
class Tests(unittest.TestCase):
 def test_mit(self):self.assertEqual(row("mit")[3],"MIT")
 def test_alias(self):self.assertEqual(row("Apache 2.0")[3],"Apache-2.0")
 def test_expression(self):self.assertEqual(row("MIT OR BSD-3-Clause")[-1],"Manual review")
 def test_missing(self):self.assertEqual(row(None)[-1],"Missing/unspecified")
 def test_unknown(self):self.assertEqual(row("custom")[-1],"Manual review")
 def test_duplicates(self):
  a={"name":"a","version":"1","license":"MIT"}
  with self.assertRaises(ValueError):analyze({"packages":[a,a]})
 def test_bad_license(self):
  with self.assertRaises(ValueError):row(["MIT"])
