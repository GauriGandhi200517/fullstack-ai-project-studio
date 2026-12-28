import unittest
from logic import analyze,syll
class TestLogic(unittest.TestCase):
    def test_known_count(self):
        d=analyze({'text':'Cats run. Dogs sleep.','limit':5});self.assertEqual(d['words'],4);self.assertEqual(d['sentences'],2);self.assertEqual(d['avg_words'],2);self.assertEqual(d['estimated_syllables'],4)
    def test_long_sentence(self):
        d=analyze({'text':'One two three four five six seven. Short.','limit':5});self.assertEqual(d['long_sentences'],1);self.assertTrue(d['details'][0]['flagged'])
    def test_paragraphs(self):
        d=analyze({'text':'First paragraph.\n\nSecond paragraph.','limit':10});self.assertEqual(d['paragraphs'],2)
    def test_repeated_term(self):
        d=analyze({'text':'Car car and car.','limit':10});self.assertEqual(d['terms'][0],{'term':'car','count':3})
    def test_nonwords(self):
        self.assertRaises(ValueError,analyze,{'text':'123...','limit':10})
    def test_limits(self):
        self.assertRaises(ValueError,analyze,{'text':'word '*4000,'limit':10});self.assertRaises(ValueError,analyze,{'text':'hello','limit':True})
