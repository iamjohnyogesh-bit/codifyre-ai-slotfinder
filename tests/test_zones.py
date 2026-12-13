"""Tests for timezone parsing and conversions."""

import datetime as dt
import unittest

from slotfinder.zones import (
    Participant,
    ZoneError,
    is_weekday,
    local_window,
    next_weekdays,
    offset_label,
    parse_window,
    parse_zones,
    utc_window,
)

MONDAY = dt.date(2026, 12, 14)


class ParseZonesTests(unittest.TestCase):
    def test_plain_list(self):
        people = parse_zones("Asia/Kolkata,Europe/London")
        self.assertEqual([person.zone_name for person in people], ["Asia/Kolkata", "Europe/London"])
        self.assertEqual([person.label for person in people], ["Asia/Kolkata", "Europe/London"])

    def test_labelled_list(self):
        people = parse_zones("Yogesh=Asia/Kolkata, Priya=Europe/London")
        self.assertEqual([person.label for person in people], ["Yogesh", "Priya"])

    def test_whitespace_tolerated(self):
        people = parse_zones(" Asia/Kolkata , Europe/London ")
        self.assertEqual(len(people), 2)

    def test_unknown_zone_rejected(self):
        with self.assertRaises(ZoneError):
            parse_zones("Mars/Olympus_Mons")

    def test_empty_spec_rejected(self):
        with self.assertRaises(ZoneError):
            parse_zones("  ,  ")


class WindowTests(unittest.TestCase):
    def test_plain_hours(self):
        self.assertEqual(parse_window("9-18"), (9.0, 18.0))

    def test_half_hours(self):
        self.assertEqual(parse_window("9:30-18:30"), (9.5, 18.5))

    def test_reversed_window_rejected(self):
        with self.assertRaises(ZoneError):
            parse_window("18-9")

    def test_garbage_rejected(self):
        with self.assertRaises(ZoneError):
            parse_window("all day")


class ConversionTests(unittest.TestCase):
    def test_utc_bounds_of_a_kolkata_day(self):
        person = Participant("Yogesh", "Asia/Kolkata")
        start, end = local_window(person, MONDAY, 9.0, 18.0)
        self.assertEqual(start, dt.datetime(2026, 12, 14, 3, 30, tzinfo=dt.timezone.utc))
        self.assertEqual(end, dt.datetime(2026, 12, 14, 12, 30, tzinfo=dt.timezone.utc))

    def test_winter_london_is_utc(self):
        person = Participant("Priya", "Europe/London")
        start, _ = local_window(person, MONDAY, 9.0, 18.0)
        self.assertEqual(start, dt.datetime(2026, 12, 14, 9, 0, tzinfo=dt.timezone.utc))

    def test_summer_london_shifts(self):
        person = Participant("Priya", "Europe/London")
        start, _ = local_window(person, dt.date(2026, 7, 13), 9.0, 18.0)
        self.assertEqual(start, dt.datetime(2026, 7, 13, 8, 0, tzinfo=dt.timezone.utc))

    def test_union_window(self):
        people = parse_zones("Asia/Kolkata,Europe/London")
        start, end = utc_window(people, MONDAY, 9.0, 18.0)
        self.assertEqual(start, dt.datetime(2026, 12, 14, 3, 30, tzinfo=dt.timezone.utc))
        self.assertEqual(end, dt.datetime(2026, 12, 14, 18, 0, tzinfo=dt.timezone.utc))

    def test_local_conversion(self):
        person = Participant("Yogesh", "Asia/Kolkata")
        moment = dt.datetime(2026, 12, 14, 9, 0, tzinfo=dt.timezone.utc)
        self.assertEqual(person.local(moment).strftime("%H:%M"), "14:30")

    def test_offset_labels(self):
        moment = dt.datetime(2026, 12, 14, 9, 0, tzinfo=dt.timezone.utc)
        self.assertEqual(offset_label(Participant("Y", "Asia/Kolkata"), moment), "UTC+05:30")
        self.assertEqual(offset_label(Participant("P", "Europe/London"), moment), "UTC+00:00")
        self.assertEqual(offset_label(Participant("A", "America/New_York"), moment), "UTC-05:00")


class CalendarTests(unittest.TestCase):
    def test_is_weekday(self):
        self.assertTrue(is_weekday(MONDAY))
        self.assertFalse(is_weekday(dt.date(2026, 12, 19)))

    def test_next_weekdays_skips_weekend(self):
        days = next_weekdays(dt.date(2026, 12, 18), 4)
        self.assertEqual(days[0], dt.date(2026, 12, 18))
        self.assertEqual(days[1], dt.date(2026, 12, 21))
        self.assertEqual(len(days), 4)


if __name__ == "__main__":
    unittest.main()
