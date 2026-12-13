"""Tests for slot generation and ranking."""

import datetime as dt
import unittest

from slotfinder.slots import describe_overlap, find_best, find_slots
from slotfinder.zones import parse_zones

MONDAY = dt.date(2026, 12, 14)
SATURDAY = dt.date(2026, 12, 19)


class SlotTests(unittest.TestCase):
    def setUp(self):
        self.people = parse_zones("Yogesh=Asia/Kolkata,Priya=Europe/London")

    def test_slots_found(self):
        result = find_slots(self.people, MONDAY, duration_min=45)
        self.assertTrue(result.slots)
        self.assertEqual(result.note, "")

    def test_every_slot_is_inside_both_working_days(self):
        result = find_slots(self.people, MONDAY, duration_min=45, top=50)
        for slot in result.slots:
            for local in slot.locals:
                self.assertGreaterEqual(local.start.hour, 9)
                self.assertLessEqual(local.end.hour, 18)

    def test_slot_length(self):
        result = find_slots(self.people, MONDAY, duration_min=30)
        self.assertEqual(result.slots[0].duration_minutes, 30)

    def test_duration_must_fit_the_overlap(self):
        # The shared window is 09:00-12:30 GMT (3.5 hours).
        self.assertTrue(find_slots(self.people, MONDAY, duration_min=180).slots)
        self.assertFalse(find_slots(self.people, MONDAY, duration_min=240).slots)

    def test_best_slot_sits_near_the_middle_of_the_overlap(self):
        result = find_slots(self.people, MONDAY, duration_min=45)
        best = result.slots[0]
        self.assertEqual(best.start_utc, dt.datetime(2026, 12, 14, 10, 45, tzinfo=dt.timezone.utc))

    def test_top_limits_results(self):
        self.assertEqual(len(find_slots(self.people, MONDAY, top=2).slots), 2)

    def test_weekend_has_no_slots(self):
        result = find_slots(self.people, SATURDAY)
        self.assertEqual(result.slots, [])
        self.assertEqual(result.note, "weekend")

    def test_no_overlap_between_kolkata_and_new_york(self):
        people = parse_zones("Yogesh=Asia/Kolkata,Ana=America/New_York")
        result = find_slots(people, MONDAY, duration_min=30)
        self.assertEqual(result.slots, [])
        self.assertIn("no slot", result.note)

    def test_wider_window_creates_a_tiny_overlap(self):
        people = parse_zones("Yogesh=Asia/Kolkata,Ana=America/New_York")
        result = find_slots(people, MONDAY, duration_min=30, work_start=8.0, work_end=20.0)
        self.assertTrue(result.slots)

    def test_scores_are_sorted(self):
        result = find_slots(self.people, MONDAY, top=50)
        scores = [slot.score for slot in result.slots]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_bad_arguments(self):
        with self.assertRaises(ValueError):
            find_slots(self.people, MONDAY, duration_min=0)
        with self.assertRaises(ValueError):
            find_slots(self.people, MONDAY, step_min=0)


class MultiDayTests(unittest.TestCase):
    def test_best_day_first(self):
        people = parse_zones("Yogesh=Asia/Kolkata,Priya=Europe/London")
        results = find_best(people, MONDAY, days=3)
        self.assertEqual(len(results), 3)
        self.assertEqual(results[0].date, MONDAY)

    def test_weekend_skipped(self):
        people = parse_zones("Yogesh=Asia/Kolkata,Priya=Europe/London")
        results = find_best(people, dt.date(2026, 12, 18), days=3)
        self.assertEqual([result.date for result in results],
                         [dt.date(2026, 12, 18), dt.date(2026, 12, 21), dt.date(2026, 12, 22)])

    def test_days_without_slots_sort_last(self):
        people = parse_zones("Yogesh=Asia/Kolkata,Ana=America/New_York")
        results = find_best(people, MONDAY, days=2)
        self.assertFalse(results[0].slots)


class OverlapTests(unittest.TestCase):
    def test_overlap_bounds(self):
        people = parse_zones("Yogesh=Asia/Kolkata,Priya=Europe/London")
        start, end = describe_overlap(people, MONDAY)
        self.assertEqual(start, dt.datetime(2026, 12, 14, 9, 0, tzinfo=dt.timezone.utc))
        self.assertEqual(end, dt.datetime(2026, 12, 14, 12, 30, tzinfo=dt.timezone.utc))

    def test_no_overlap(self):
        people = parse_zones("Asia/Kolkata,America/New_York")
        self.assertEqual(describe_overlap(people, MONDAY), (None, None))


if __name__ == "__main__":
    unittest.main()
