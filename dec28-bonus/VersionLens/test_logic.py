import unittest
from logic import analyze,parse,matches

BASE={"versions":"0.9.8\n1.2.4\n1.3.0\n1.4.0-beta.1\n1.4.0\n2.0.0","current":"1.2.3","constraints":"^1.2.0\n<1.4.0","includePrerelease":False}
class Logic(unittest.TestCase):
    def test_recommend(self):
        r=analyze(BASE); self.assertEqual(r["recommended"],"1.3.0"); self.assertEqual(r["releaseChange"],"Minor"); self.assertEqual(r["eligibleCount"],2)
    def test_prerelease_numeric_order(self):
        self.assertLess(parse("1.0.0-rc.2"),parse("1.0.0-rc.10")); self.assertLess(parse("1.0.0-rc.10"),parse("1.0.0"))
    def test_include_prerelease(self):
        self.assertEqual(analyze(dict(BASE,includePrerelease=True))["recommended"],"1.4.0-beta.1")
    def test_caret_zero(self):
        self.assertTrue(matches("0.2.8","^0.2.1")); self.assertFalse(matches("0.3.0","^0.2.1"))
    def test_tilde_and_metadata(self):
        self.assertTrue(matches("1.2.99","~1.2.3")); self.assertFalse(matches("1.3.0","~1.2.3"));self.assertEqual(parse("1.0.0+a"),parse("1.0.0+b"))
    def test_invalid_version_and_rules(self):
        with self.assertRaises(ValueError): parse("01.2.3")
        with self.assertRaises(ValueError): analyze(dict(BASE,constraints=">=1.0.0 || <2.0.0"))
