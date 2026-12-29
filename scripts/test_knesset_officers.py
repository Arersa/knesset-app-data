import unittest
from knesset_officers import alerts, merge, people_of, ranges, terms


def row(pid, code, start, end, gender=251, k=26):
    return {"PersonID": pid, "KnessetNum": k, "PositionID": code, "StartDate": f"{start}T00:00:00", "FinishDate": f"{end}T00:00:00" if end else None,
            "KNS_Person": {"FirstName": "א", "LastName": "ב ", "GenderID": gender}}


def person(pid, *roles):
    return {"id": pid, "first": "א", "last": "ב", "f": False, "roles": [{"code": c, "from": f, "to": t, "k": [26]} for c, f, t in roles]}


class T(unittest.TestCase):
    def test_ranges(self):
        self.assertEqual(ranges([29, 30, 33])[:3], [(0, 29), (30, 33), (33, 2_000_000_000)])

    def test_a_row_per_knesset_is_one_term(self):
        got = people_of([row(1, 33, "2022-11-15", "2026-11-10", 250, 25), row(1, 33, "2026-11-10", None, 250), row(1, 33, "2020-04-01", "2022-11-15", 250, 24)])
        self.assertEqual(got, [{"id": 1, "first": "א", "last": "ב", "f": True, "roles": [{"code": 33, "from": "2020-04-01", "to": None, "k": [24, 25, 26]}]}])

    def test_terms_apart(self):
        # Another role, and the same one years later, are terms of their own
        got = terms([{"code": 724, "from": "1999-06-07", "to": "2003-02-17", "k": [1]}, {"code": 724, "from": "2006-04-17", "to": "2010-09-30", "k": [1]}, {"code": 46, "from": "2004-01-01", "to": "2005-01-01", "k": [1]}])
        self.assertEqual([(r["code"], r["from"]) for r in got], [(724, "1999-06-07"), (46, "2004-01-01"), (724, "2006-04-17")])

    def test_a_term_inside_another(self):
        self.assertEqual(terms([{"code": 1, "from": "2009-01-01", "to": "2013-01-01", "k": [1]}, {"code": 1, "from": "2009-02-01", "to": "2010-01-01", "k": [1]}]), [{"code": 1, "from": "2009-01-01", "to": "2013-01-01", "k": [1]}])

    def test_known_wrong_date(self):
        self.assertEqual(people_of([row(1996, 46, "2021-04-01", None)])[0]["roles"][0]["from"], "2022-04-01")

    def test_nobody_is_removed(self):
        self.assertEqual([p["id"] for p in merge([person(2, (46, "1999-01-01", "2001-01-01"))], [person(5), person(1)])], [1, 2, 5])

    def test_alerts(self):
        old = [person(1, (23119, "2023-01-10", None))]
        new = [person(1, (23119, "2023-01-10", "2026-11-23")), person(2, (23119, "2026-11-23", None), (999, "2026-11-23", None))]
        got = alerts(old, new)
        self.assertIn("999 has no name", got[0])
        self.assertEqual(sum("started" in g for g in got), 2)
        self.assertEqual(sum("left" in g for g in got), 1)
        self.assertEqual(alerts(new, new), [])  # once
        self.assertEqual(alerts([], old), [])  # the first run


if __name__ == "__main__":
    unittest.main()
