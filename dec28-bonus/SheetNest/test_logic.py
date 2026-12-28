import unittest
from logic import analyze

BASE={"paperWidth":210,"paperHeight":297,"cardWidth":85,"cardHeight":55,"margin":10,"gap":3,"quantity":125}
class Logic(unittest.TestCase):
    def test_best_orientation(self):
        r=analyze(BASE); self.assertEqual(r["best"]["perSheet"],9); self.assertEqual(r["best"]["sheets"],14); self.assertEqual(r["unusedLastSheet"],1)
    def test_rotated_can_win(self):
        r=analyze(dict(BASE,paperWidth=170,paperHeight=300,margin=5)); self.assertEqual(r["best"]["orientation"],"Rotated")
    def test_too_large(self):
        with self.assertRaises(ValueError): analyze(dict(BASE,cardWidth=1000,cardHeight=1000))
    def test_no_space(self):
        with self.assertRaises(ValueError): analyze(dict(BASE,margin=100,paperWidth=100))
    def test_preview_bounds(self):
        r=analyze(BASE); self.assertTrue(all(x["x"]+x["width"]<=r["paperWidth"]-r["margin"] for x in r["preview"]))
    def test_reject_bool(self):
        with self.assertRaises(ValueError): analyze(dict(BASE,quantity=True))
