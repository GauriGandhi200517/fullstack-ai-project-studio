import unittest,itertools
from logic import analyze
def input_():return dict(width=9,height=9,gap=1,pieces=[['A',4,4,4,False]])
class TestLogic(unittest.TestCase):
    def test_fit_and_area(self):
        d=analyze(input_());self.assertEqual(d['packed'],4);self.assertEqual(d['unplaced_count'],0);self.assertEqual(d['occupancy_percent'],round(64/81*100,2));self.assertEqual(d['shelves'],2)
        for p in d['placed']:
            self.assertGreaterEqual(p['x'],0);self.assertGreaterEqual(p['y'],0);self.assertLessEqual(p['x']+p['w'],9);self.assertLessEqual(p['y']+p['h'],9)
        for a,b in itertools.combinations(d['placed'],2):
            self.assertTrue(a['x']+a['w']+1<=b['x'] or b['x']+b['w']+1<=a['x'] or a['y']+a['h']+1<=b['y'] or b['y']+b['h']+1<=a['y'])
    def test_rotate(self):
        x=dict(width=10,height=4,gap=0,pieces=[['B',4,10,1,True]]);self.assertTrue(analyze(x)['placed'][0]['rotated']);x['pieces'][0][-1]=False;self.assertEqual(analyze(x)['packed'],0)
    def test_overflow(self):
        x=input_();x['pieces'][0][3]=5;self.assertEqual(analyze(x)['unplaced_count'],1)
    def test_max_count(self):
        x=input_();x['pieces']=[['X',1,1,100,True],['Y',1,1,1,True]];self.assertRaises(ValueError,analyze,x)
    def test_reject_boolean_numeric(self):
        x=input_();x['width']=True;self.assertRaises(ValueError,analyze,x)
    def test_duplicate_type(self):
        x=input_();x['pieces'].append(['A',2,2,1,False]);self.assertRaises(ValueError,analyze,x)
    def test_decimal_fit(self):
        d=analyze({'width':1,'height':1,'gap':.1,'pieces':[['A',.2,.4,3,False]]})
        self.assertEqual(d['packed'],3)
        self.assertEqual(d['placed'][-1]['x'],.6)
