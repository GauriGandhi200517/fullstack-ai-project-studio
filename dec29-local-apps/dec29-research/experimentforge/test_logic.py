import copy,unittest,json
from pathlib import Path
from app_logic import analyze
from common import ValidationError
D=json.loads(Path(__file__).with_name('config.json').read_text())['demo']
class LogicTests(unittest.TestCase):
    def test_demo(self):self.assertEqual([m['value'] for m in analyze(D)['metrics']],[11,6,5])
    def test_seed_reproducible(self):self.assertEqual(analyze(D),analyze(copy.deepcopy(D)))
    def test_order_independent(self):
        d=copy.deepcopy(D);d['units'].reverse();self.assertEqual(analyze(d),analyze(D))
    def test_unique_assignments(self):self.assertEqual(len({r[0] for r in analyze(D)['table']}),11)
    def test_block_constraints(self):
        d=copy.deepcopy(D);d['ratio']=99;r=analyze(d)
        for b in ('Batch A','Batch B','Batch C'):self.assertEqual({x[2] for x in r['table'] if x[1]==b},{'Treatment','Control'})
    def test_invalid_ratio(self):
        d=copy.deepcopy(D);d['ratio']=100;self.assertRaises(ValidationError,analyze,d)
    def test_duplicate_id(self):
        d=copy.deepcopy(D);d['units'][1]['unit']=d['units'][0]['unit'];self.assertRaises(ValidationError,analyze,d)
    def test_invalid_seed(self):
        d=copy.deepcopy(D);d['seed']=4.5;self.assertRaises(ValidationError,analyze,d)
