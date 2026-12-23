import unittest
from unittest import mock
import plenum_seating
from plenum_seating import seat_number, people_of, check_lobby, shared_seats, alerts, merge, guard, with_ids, resolve_ids, MAX_LOST

A = [[1, "א", "ב", "ליכוד", 10], [2, "ג", "ד", "יש עתיד", 20]]


class T(unittest.TestCase):
    def test_seat_number(self):
        self.assertEqual(seat_number("43"), 43)
        self.assertEqual(seat_number(7), 7)
        self.assertIsNone(seat_number(""))
        self.assertIsNone(seat_number(None))
        self.assertEqual(seat_number("146"), 146)
        self.assertEqual(seat_number("201"), 201)  # no upper limit
        self.assertIsNone(seat_number("0"))
        self.assertIsNone(seat_number("4.5"))

    def test_people_of(self):
        lobby = {
            "mks": [{"MkId": 1, "Firstname": "א", "Lastname": "ב", "FactionName": "ליכוד"}],
            "governmentPositions": [
                {"MkId": 1, "Fullname": "א ב", "IsMk": True},
                {"MkId": 878, "Fullname": "יאיר לפיד", "IsMk": False, "FactionName": ""},
                {"MkId": 878, "Fullname": "יאיר לפיד", "IsMk": False},  # a row per role
                {"MkId": 9, "Fullname": "", "IsMk": False},
            ],
        }
        people = people_of(lobby)
        self.assertEqual(list(people), [1, 878])
        self.assertEqual(people[1]["FactionName"], "ליכוד")
        self.assertEqual((people[878]["Lastname"], people[878]["FactionName"]), ("יאיר לפיד", None))
        self.assertEqual(list(people_of({"mks": lobby["mks"]})), [1])

    def test_check_lobby(self):
        mk = {"MkId": 1, "Firstname": "א", "Lastname": "ב", "FactionName": "ליכוד"}
        gov = {"MkId": 2, "Fullname": "ג ד", "IsMk": True}
        check_lobby({"mks": [mk], "governmentPositions": [gov]})  # no minister outside the Knesset is fine
        for bad in (None, {"mks": []}, {"mks": [mk]}, {"mks": [mk], "governmentPositions": []}, {"mks": [mk], "governmentPositions": [{"MkId": 2, "Fullname": "ג ד"}]}):
            with self.assertRaises(RuntimeError):
                check_lobby(bad)

    def test_shared_seats(self):
        self.assertEqual(shared_seats([*A, [3, "ה", "ו", "ש\"ס", 20]]), {20: ["ג ד", "ה ו"]})

    def test_alerts(self):
        minister = [3, "", "ה ו", None, 13]
        old = [{"seats": [*A, minister]}]
        self.assertEqual(alerts([], A), [])
        self.assertEqual(alerts(old, [*A, minister]), [])
        self.assertIn("no seated minister", alerts(old, A)[0])
        self.assertIn("[21]", alerts(old, [*A, minister, [4, "ז", "ח", "x", 21]])[0])
        # Said once: the next run has this copy
        self.assertEqual(alerts([{"seats": A}, *old], A), [])

    def test_same_seating_moves_last(self):
        data = {"seatings": [{"since": "2026-12-11", "last": "2026-12-11", "seats": A}]}
        renamed = [[1, "א.", "ב", "ליכוד", 10], A[1]]
        self.assertFalse(merge(data, renamed, "2026-12-14"))
        self.assertEqual(len(data["seatings"]), 1)
        self.assertEqual(data["seatings"][0]["last"], "2026-12-14")
        self.assertEqual(data["seatings"][0]["seats"][0][1], "א.")

    def test_moved_seat_is_new_seating(self):
        data = {"seatings": [{"since": "2026-12-11", "last": "2026-12-13", "seats": A}]}
        self.assertTrue(merge(data, [A[0], [2, "ג", "ד", "יש עתיד", 21]], "2026-12-14"))
        self.assertEqual([s["since"] for s in data["seatings"]], ["2026-12-14", "2026-12-11"])
        self.assertEqual(data["seatings"][1]["last"], "2026-12-13")

    def test_faction_change_is_new_seating(self):
        data = {"seatings": [{"since": "2026-12-11", "last": "2026-12-13", "seats": A}]}
        self.assertTrue(merge(data, [A[0], [2, "ג", "ד", "כחול לבן", 20]], "2026-12-14"))

    def test_empty_file(self):
        data = {}
        self.assertTrue(merge(data, A, "2026-12-14"))
        self.assertEqual(data["seatings"][0]["since"], "2026-12-14")

    def test_with_ids(self):
        # The site id's KnsID is kept only when it is a person with that name; no lookups here
        known = {900: {"FirstName": "א", "LastName": "ב"}}
        with mock.patch.object(plenum_seating, "knesset_mks", return_value={}), mock.patch.object(plenum_seating, "people_by_id_safe", return_value=known):
            self.assertEqual(with_ids(A, {1: 900, 2: 901}), [A[0] + [900], A[1] + [None]])
            # A row that already had an id gets the new one, not a 7th field
            self.assertEqual(with_ids([A[0] + [5]], {1: 900}), [A[0] + [900]])

    def test_resolve_ids(self):
        P = lambda f, l: {"FirstName": f, "LastName": l}  # noqa: E731
        mks = {30662: P("מתן", "כהנא"), 30969: P("טל", "אוחנה"), 30929: P("יאיא (יאיר)", "פינק"), 1: P("משה", "כהן"), 2: P("משה", "כהן")}
        seats = [
            [1030, "מתן", "כהנא", "f", 1, 32208],  # a KnsID that is no person: the MK by name
            [1138, "טל", "אוחנה חכמון", "f", 2, 35811],  # the site adds a word to the last name
            [1173, "\u05b7יאיא (יאיר)", "פינק", "f", 3, None],  # a vowel mark on the site
            [771, "", "אבי דיכטר", "f", 4, 4395],  # a minister who is not an MK this term: the KnsID, checked by name
            [5, "משה", "כהן", "f", 5, None],  # two MKs with that name: unknown
            [6, "", "אופיר סופר", "f", 6, 99],  # 99 is someone else: unknown
        ]
        known = {4395: P("אבי", "דיכטר"), 99: P("דוד", "לוי")}
        self.assertEqual([s[5] for s in resolve_ids(seats, mks, known)], [30662, 30969, 30929, 4395, None, None])

    def test_guard_small_change_saves(self):
        data = {"seatings": [{"since": "2026-12-11", "last": "2026-12-13", "seats": A}]}
        self.assertEqual(guard(data, A[:1], "2026-12-14"), ("save", "2026-12-14"))
        self.assertNotIn("pending", data)

    def test_guard_big_loss_waits_for_a_second_run(self):
        many = [[i, "פ", "ל", "סיעה", i] for i in range(1, 121)]
        data = {"seatings": [{"since": "2026-12-11", "last": "2026-12-13", "seats": many}]}
        few = many[: 120 - MAX_LOST - 1]
        self.assertEqual(guard(data, few, "2026-12-14"), ("pending", "2026-12-14"))
        self.assertEqual(data["pending"]["since"], "2026-12-14")
        # The next run sees the same: saved, from the day it was first seen
        self.assertEqual(guard(data, few, "2026-12-15"), ("save", "2026-12-14"))
        self.assertNotIn("pending", data)

    def test_guard_bad_answer_then_normal(self):
        many = [[i, "פ", "ל", "סיעה", i] for i in range(1, 121)]
        data = {"seatings": [{"since": "2026-12-11", "last": "2026-12-13", "seats": many}]}
        guard(data, many[:90], "2026-12-14")
        self.assertIn("pending", data)
        # A different big loss is pending again (not saved); the normal seating clears it
        self.assertEqual(guard(data, many[:80], "2026-12-15")[0], "pending")
        self.assertEqual(guard(data, many, "2026-12-16"), ("save", "2026-12-16"))
        self.assertNotIn("pending", data)


if __name__ == "__main__":
    unittest.main()
