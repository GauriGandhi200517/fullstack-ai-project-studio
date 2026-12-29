import copy,unittest,json
from pathlib import Path
from app_logic import analyze
from common import ValidationError
D=json.loads(Path(__file__).with_name('config.json').read_text())['demo']
class LogicTests(unittest.TestCase):
    def test_completeness(self):self.assertEqual([m['value'] for m in analyze(D)['metrics']],[5,'80.0%',2])
    def test_medians(self):
        r=analyze(D)['table'];self.assertEqual(r[0][-2:],[ '3.5','50.0%']);self.assertEqual(r[1][-2:],['4.5','75.0%'])
    def test_missing_absent_rows_equal(self):
        d=copy.deepcopy(D);d['responses']=[x for x in d['responses'] if x['rating']!='Missing'];self.assertEqual(analyze(d)['metrics'],analyze(D)['metrics'])
    def test_duplicate_rejected(self):
        d=copy.deepcopy(D);d['responses'].append(copy.deepcopy(d['responses'][0]));self.assertRaises(ValidationError,analyze,d)
    def test_bad_rating(self):
        d=copy.deepcopy(D);d['responses'][0]['rating']='6';self.assertRaises(ValidationError,analyze,d)
    def test_all_missing(self):
        d=copy.deepcopy(D);[x.update(rating='Missing') for x in d['responses']];r=analyze(d);self.assertEqual(r['metrics'][1]['value'],'0.0%');self.assertEqual(r['table'][0][-2:],['—','—'])
    def test_case_normalization(self):
        d=copy.deepcopy(D);d['responses'][0]['respondent']=d['responses'][0]['respondent'].lower();d['responses'][0]['item']='clarity';self.assertEqual(analyze(d)['metrics'],analyze(D)['metrics'])
