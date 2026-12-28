import unittest
from logic import analyze
def input_():
    return dict(loads=[[1,2,1],[17,5,2],[18,4,3]],peak_start=16,peak_end=20,peak_rate=10,off_rate=5,shift_to=1)
class TestLogic(unittest.TestCase):
    def test_cost_conservation(self):
        d=analyze(input_());self.assertEqual(d['total_kwh'],11);self.assertEqual(d['baseline_cost'],100);self.assertEqual(d['scenario_cost'],75);self.assertEqual(d['difference'],25);self.assertEqual(d['moved_kwh'],5);self.assertAlmostEqual(sum(h['scenario'] for h in d['hours']),11)
    def test_peak_invalid(self):
        x=input_();x['shift_to']=17;self.assertRaises(ValueError,analyze,x)
    def test_duplicate_hour(self):
        x=input_();x['loads'].append([17,1,0]);self.assertRaises(ValueError,analyze,x)
    def test_shiftable_over_quantity(self):
        x=input_();x['loads']=[[2,1,3]];self.assertRaises(ValueError,analyze,x)
    def test_negative_difference(self):
        x=input_();x['peak_rate']=2;self.assertLess(analyze(x)['difference'],0)
    def test_nonfinite(self):
        x=input_();x['peak_rate']=float('nan');self.assertRaises(ValueError,analyze,x)
