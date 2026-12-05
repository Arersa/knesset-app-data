import unittest
from plenum_youtube import plenum_day, iso_seconds


class T(unittest.TestCase):
    def test_titles(self):
        self.assertEqual(plenum_day("שידור חי | מליאת הכנסת | 1.12.26"), "2026-12-01")
        self.assertEqual(plenum_day("שידור חי | מליאת הכנסת | 01.12.26"), "2026-12-01")
        self.assertEqual(plenum_day("שידור חי | מליאת הכנסת - ציון יום בן גוריון בכנסת | 16.11.26"), "2026-11-16")
        self.assertIsNone(plenum_day("שידור חי | ועדות הכנסת | 01.12.26"))
        self.assertIsNone(plenum_day("שבר שיא של יותר מ-30 שנה: הנאום החריג של השר שלמה קרעי"))
        self.assertIsNone(plenum_day("שידור חי | מליאת הכנסת | 31.2.26"))

    def test_duration(self):
        self.assertEqual(iso_seconds("PT5H59M50S"), 21590)
        self.assertEqual(iso_seconds("PT47M15S"), 2835)
        self.assertIsNone(iso_seconds("x"))


if __name__ == "__main__":
    unittest.main()
