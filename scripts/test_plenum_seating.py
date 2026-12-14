import unittest
from plenum_seating import seat_number, merge, guard, with_ids, MAX_LOST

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

    def test_with_ids(self):
        self.assertEqual(with_ids(A, {1: 900}), [A[0] + [900], A[1] + [None]])
        # A row that already had an id gets the new one, not a 7th field
        self.assertEqual(with_ids([A[0] + [5]], {1: 900}), [A[0] + [900]])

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
