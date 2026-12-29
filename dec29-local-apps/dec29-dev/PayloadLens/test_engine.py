import unittest
from engine import analyze
def f(raw):return analyze({"raw":raw})
class Tests(unittest.TestCase):
 def test_spaces(self):self.assertEqual(f('{ "x": 1 }')["metrics"][1]["value"],7)
 def test_utf8(self):self.assertEqual(f('{"x":"é"}')["rows"][0][2],4)
 def test_orders(self):self.assertEqual(f('{"x":"hello","y":1}')["rows"][0][0],"x")
 def test_array(self):self.assertEqual(f('[null,true,1]')["rows"][0][1],"null")
 def test_duplicate(self):
  with self.assertRaises(ValueError):f('{"x":1,"x":2}')
 def test_scalar(self):
  with self.assertRaises(ValueError):f('1')
 def test_nan(self):
  with self.assertRaises(ValueError):f('{"x":1e999}')
 def test_depth(self):
  with self.assertRaises(ValueError):f('['*32+'0'+']'*32)
