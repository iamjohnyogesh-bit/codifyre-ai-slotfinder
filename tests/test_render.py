"""Tests for the text, markdown and JSON renderers."""

import datetime as dt
import json
import unittest

from slotfinder.render import render_json, render_markdown, render_text
from slotfinder.slots import find_slots
from slotfinder.zones import parse_zones

MONDAY = dt.date(2026, 12, 14)


class RenderTests(unittest.TestCase):
    def setUp(self):
        self.people = parse_zones("Yogesh=Asia/Kolkata,Priya=Europe/London")
        self.results = [find_slots(self.people, MONDAY, duration_min=45, top=3)]

    def test_text_header(self):
        text = render_text(self.results, self.people, 45, 9.0, 18.0, 15)
        self.assertIn("Codifyre AI slotfinder", text)
        self.assertIn("Yogesh (Asia/Kolkata, UTC+05:30)", text)
        self.assertIn("45 min meeting", text)

    def test_text_slots(self):
        text = render_text(self.results, self.people, 45, 9.0, 18.0, 15)
        self.assertIn("Mon 14 Dec 2026", text)
        self.assertIn("16:15-17:00 IST", text)
        self.assertIn("comfort", text)

    def test_text_recommendation(self):
        text = render_text(self.results, self.people, 45, 9.0, 18.0, 15)
        self.assertIn("Recommended: Mon 14 Dec 2026", text)

    def test_text_no_slot_day(self):
        people = parse_zones("Asia/Kolkata,America/New_York")
        results = [find_slots(people, MONDAY, duration_min=30)]
        text = render_text(results, people, 30, 9.0, 18.0, 15)
        self.assertIn("no slot where every timezone is inside working hours", text)
        self.assertNotIn("Recommended", text)

    def test_markdown_table(self):
        md = render_markdown(self.results, self.people, 45, 9.0, 18.0)
        self.assertIn("# Meeting slots", md)
        self.assertIn("| # | Yogesh (Asia/Kolkata) | Priya (Europe/London) | UTC | Comfort |", md)
        self.assertIn("16:15-17:00 IST", md)
        self.assertIn("10:45-11:30 GMT", md)

    def test_json_shape(self):
        payload = json.loads(render_json(self.results, self.people, 45))
        self.assertEqual(payload["duration_minutes"], 45)
        self.assertEqual(len(payload["participants"]), 2)
        day = payload["days"][0]
        self.assertEqual(day["date"], "2026-12-14")
        self.assertTrue(day["slots"])
        slot = day["slots"][0]
        self.assertIn("start_utc", slot)
        self.assertEqual(len(slot["locals"]), 2)

    def test_json_for_empty_day(self):
        people = parse_zones("Asia/Kolkata,America/New_York")
        results = [find_slots(people, MONDAY, duration_min=30)]
        payload = json.loads(render_json(results, people, 30))
        self.assertEqual(payload["days"][0]["slots"], [])
        self.assertIn("note", payload["days"][0])


if __name__ == "__main__":
    unittest.main()
