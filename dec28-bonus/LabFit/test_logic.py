import unittest
from logic import analyze
def input_():
    return dict(points=[[0,1],[1,3],[2,5],[3,7]],tolerance=.01,predict=1.5)
class TestLogic(unittest.TestCase):
    def test_perfect_fit(self):
        d=analyze(input_());self.assertEqual(d['slope'],2);self.assertEqual(d['intercept'],1);self.assertEqual(d['r2'],1);self.assertEqual(d['rmse'],0);self.assertEqual(d['predicted'],4);self.assertFalse(d['extrapolation'])
    def test_constant(self):
        x=input_();x['points']=[[0,4],[1,4],[2,4]];self.assertIsNone(analyze(x)['r2'])
    def test_predict_extrapolation(self):
        x=input_();x['predict']=4;self.assertTrue(analyze(x)['extrapolation'])
    def test_noise_flagged(self):
        x=input_();x['points'][-1]=[3,11];self.assertGreater(analyze(x)['flagged'],0)
    def test_repeated_x_invalid(self):
        x=input_();x['points']=[[1,2],[1,3],[1,4]];self.assertRaises(ValueError,analyze,x)
    def test_nonfinite(self):
        x=input_();x['tolerance']=float('inf');self.assertRaises(ValueError,analyze,x)
