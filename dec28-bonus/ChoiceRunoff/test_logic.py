import unittest
from logic import analyze
def sample():
    return {'choices':['A','B','C'],'ballots':[{'weight':4,'ranking':['A']},{'weight':3,'ranking':['B']},{'weight':2,'ranking':['C','B']}]}
class TestLogic(unittest.TestCase):
    def test_transfer(self):
        d=analyze(sample());self.assertEqual(d['winner'],'B');self.assertEqual(d['round_count'],2);self.assertEqual(d['rounds'][0]['eliminated'],'C');self.assertEqual(d['rounds'][1]['counts']['B'],5)
    def test_tie_stops(self):
        d=analyze({'choices':['A','B','C'],'ballots':[{'weight':2,'ranking':['A']},{'weight':1,'ranking':['B']},{'weight':1,'ranking':['C']}]});self.assertIsNone(d['winner']);self.assertEqual(set(d['rounds'][0]['tie']),{'B','C'})
    def test_exhausted(self):
        x=sample();x['ballots'][-1]['ranking']=['C'];d=analyze(x);self.assertEqual(d['rounds'][1]['exhausted'],2);self.assertEqual(d['winner'],'A')
    def test_duplicate_ranking(self):
        x=sample();x['ballots'][0]['ranking']=['A','A'];self.assertRaises(ValueError,analyze,x)
    def test_bool_weight(self):
        x=sample();x['ballots'][0]['weight']=True;self.assertRaises(ValueError,analyze,x)
    def test_case_insensitive_duplicate_names(self):
        self.assertRaises(ValueError,analyze,{'choices':['A','a'],'ballots':[{'weight':1,'ranking':['A']}]})
