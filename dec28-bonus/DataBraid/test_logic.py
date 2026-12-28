import unittest
from logic import analyze

BASE={"left":"id,key\nA,x\nB,y\nC,\nD,z","right":"key,name\nx,One\ny,Two\ny,Three\n,Blank","leftKey":"key","rightKey":"key","mode":"left"}
class Logic(unittest.TestCase):
    def test_expansion_and_unmatched(self):
        r=analyze(BASE); self.assertEqual(r["outputRows"],5); self.assertEqual(r["duplicateRightKeys"],["y"]); self.assertEqual(r["unmatchedLeft"],[3,4]); self.assertEqual(r["unmatchedRight"],[4]); self.assertEqual(r["extraRowsFromDuplicates"],1)
    def test_inner_join(self):
        self.assertEqual(analyze(dict(BASE,mode="inner"))["outputRows"],3)
    def test_width_mismatch(self):
        with self.assertRaises(ValueError): analyze(dict(BASE,left="id,key\nA"))
    def test_key_missing(self):
        with self.assertRaises(ValueError): analyze(dict(BASE,leftKey="missing"))
    def test_csv_quote(self):
        r=analyze(dict(BASE,left='id,key\n"A, North",x')); self.assertEqual(r["rows"][0][0],"A, North")
    def test_output_bound(self):
        rows="key\n"+"x\n"*30
        with self.assertRaises(ValueError): analyze(dict(BASE,left=rows,right=rows))
