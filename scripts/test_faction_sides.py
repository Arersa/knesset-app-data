import unittest
from faction_sides import hole, record, sides_of


def mks(*groups):
    return [{"FactionId": f, "IsCoalition": s} for f, s, n in groups for _ in range(n)]


class T(unittest.TestCase):
    def test_sides_of(self):
        self.assertEqual(sides_of(mks((1, True, 61), (2, False, 59))), {"1": True, "2": False})
        self.assertEqual(sides_of(mks((1, True, 60), (2, False, 58), (3, True, 1), (3, False, 1))), {"1": True, "2": False})  # a tie: left out

    def test_no_coalition(self):
        self.assertEqual(sides_of(mks((1, False, 120))), {})
        self.assertEqual(sides_of(mks((1, True, 1), (1, False, 119))), {})  # the night a government is sworn in

    def test_bad_answers(self):
        for bad in ([], mks((1, True, 20)), [{"FactionId": 1}] * 120):
            with self.assertRaises(RuntimeError):
                sides_of(bad)

    def test_record(self):
        r = []
        for side, day in ((True, "2026-12-15"), (True, "2026-12-20"), (False, "2026-12-22"), (False, "2026-12-23"), (True, "2026-12-19")):
            r = record(r, side, day)
        self.assertEqual(r, [{"side": True, "from": "2026-12-15", "seen": "2026-12-20"}, {"side": False, "from": "2026-12-22", "seen": "2026-12-23"}])

    def test_hole(self):
        runs = [{"side": True, "from": "2026-12-15", "seen": "2026-12-20"}]
        self.assertEqual(hole(runs, False, "2026-12-24"), 3)
        self.assertEqual(hole(runs, False, "2026-12-21"), 0)  # the next day: nothing missed
        self.assertEqual(hole(runs, True, "2026-12-24"), 0)  # the same side after the hole
        self.assertEqual(hole([], True, "2026-12-24"), 0)

    def test_changed_twice_in_a_day(self):
        a = {"side": True, "from": "2026-12-15", "seen": "2026-12-15"}
        b = {"side": False, "from": "2026-12-16", "seen": "2026-12-16"}
        self.assertEqual(record([a, b], True, "2026-12-16"), [{**a, "seen": "2026-12-16"}])
        self.assertEqual(record([b], True, "2026-12-16"), [{**b, "side": True}])


if __name__ == "__main__":
    unittest.main()
