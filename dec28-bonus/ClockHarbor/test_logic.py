import unittest
from logic import analyze

BASE={"people":[{"name":"Delhi","tz":"Asia/Kolkata","day":"2026-12-29","start":"09:00","end":"18:30"},{"name":"London","tz":"Europe/London","day":"2026-12-29","start":"09:00","end":"17:00"},{"name":"New York","tz":"America/New_York","day":"2026-12-29","start":"08:00","end":"15:00"}],"duration":60}
class Logic(unittest.TestCase):
    def test_exact_shared_hour(self):
        r=analyze(BASE); self.assertEqual(r["overlapMinutes"],0); self.assertFalse(r["possible"])
        people=[dict(x) for x in BASE["people"]]; people[0]["end"]="19:30"
        r=analyze(dict(BASE,people=people)); self.assertEqual(r["overlapMinutes"],60); self.assertEqual(len(r["slots"]),1)
    def test_summer_dst(self):
        people=[{"name":"London","tz":"Europe/London","day":"2026-07-01","start":"09:00","end":"17:00"},{"name":"New York","tz":"America/New_York","day":"2026-07-01","start":"09:00","end":"17:00"}]
        r=analyze({"people":people,"duration":60}); self.assertEqual(r["overlapMinutes"],180)
    def test_nonexistent_boundary(self):
        people=[dict(BASE["people"][0]),dict(BASE["people"][2],day="2026-03-08",start="02:30",end="04:00")]
        with self.assertRaises(ValueError): analyze(dict(BASE,people=people))
    def test_ambiguous_boundary(self):
        people=[dict(BASE["people"][0]),dict(BASE["people"][2],day="2026-11-01",start="01:30",end="04:00")]
        with self.assertRaises(ValueError): analyze(dict(BASE,people=people))
    def test_invalid_timezone(self):
        people=[dict(BASE["people"][0],tz="Mars/Crater"),BASE["people"][1]]
        with self.assertRaises(ValueError): analyze(dict(BASE,people=people))
    def test_invalid_duration(self):
        with self.assertRaises(ValueError): analyze(dict(BASE,duration=1))
