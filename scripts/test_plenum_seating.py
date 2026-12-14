import unittest
from plenum_seating import seat_number, merge

A = [[1, "א", "ב", "ליכוד", 10], [2, "ג", "ד", "יש עתיד", 20]]


class T(unittest.TestCase):
    def test_seat_number(self):
        self.assertEqual(seat_number("43"), 43)
        self.assertEqual(seat_number(7), 7)
        self.assertIsNone(seat_number(""))
        self.assertIsNone(seat_number(None))
        self.assertIsNone(seat_number("145"))
        self.assertIsNone(seat_number("4.5"))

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


if __name__ == "__main__":
    unittest.main()
