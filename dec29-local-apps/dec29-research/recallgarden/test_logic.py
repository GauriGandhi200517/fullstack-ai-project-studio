import copy,unittest,json
from pathlib import Path
from app_logic import analyze
from common import ValidationError
DEMO=json.loads(Path(__file__).with_name('config.json').read_text())['demo']
class LogicTests(unittest.TestCase):
    def test_demo(self):
        r=analyze(DEMO);self.assertEqual([m['value'] for m in r['metrics']],[4,4,5]);self.assertEqual(len(r['table']),5)
    def test_again(self):
        r=analyze(DEMO);x=next(row for row in r['table'] if row[0]=='API idempotency');self.assertEqual(x[3:6],['1 d',2.3,'2026-12-30'])
    def test_easy(self):
        x=next(row for row in analyze(DEMO)['table'] if row[0]=='Index structures');self.assertEqual(x[3:6],['5 d',2.15,'2027-01-03'])
    def test_unrated(self):
        x=next(row for row in analyze(DEMO)['table'] if row[0]=='Regex grouping');self.assertEqual(x[5],'2026-12-31')
    def test_duplicate_rejected(self):
        d=copy.deepcopy(DEMO);d['cards'].append(copy.deepcopy(d['cards'][0]));self.assertRaises(ValidationError,analyze,d)
    def test_invalid_rating(self):
        d=copy.deepcopy(DEMO);d['cards'][0]['rating']='Impossible';self.assertRaises(ValidationError,analyze,d)
    def test_invalid_date(self):
        d=copy.deepcopy(DEMO);d['today']='2026-02-30';self.assertRaises(ValidationError,analyze,d)
    def test_ease_floor(self):
        d=copy.deepcopy(DEMO);d['cards'][0]['ease']=1.3;x=next(row for row in analyze(d)['table'] if row[0]=='API idempotency');self.assertEqual(x[4],1.3)
    def test_cap_interval(self):
        d=copy.deepcopy(DEMO);d['cards'][0].update(interval=365,rating='Easy');x=next(row for row in analyze(d)['table'] if row[0]=='API idempotency');self.assertEqual(x[3],'365 d')
