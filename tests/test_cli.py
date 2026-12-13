"""End-to-end tests for the command line interface."""

import contextlib
import io
import json
import unittest

from slotfinder.cli import main


class CliTests(unittest.TestCase):
    def run_cli(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_text_output(self):
        code, out, err = self.run_cli(
            ["--zones", "Yogesh=Asia/Kolkata,Priya=Europe/London", "--date", "2026-12-14", "--duration", "45"]
        )
        self.assertEqual(code, 0, err)
        self.assertIn("Codifyre AI slotfinder", out)
        self.assertIn("16:15-17:00 IST", out)

    def test_markdown_output(self):
        code, out, err = self.run_cli(
            ["--zones", "Asia/Kolkata,Europe/London", "--date", "2026-12-14", "--format", "md"]
        )
        self.assertEqual(code, 0, err)
        self.assertIn("| # |", out)

    def test_json_output(self):
        code, out, err = self.run_cli(
            ["--zones", "Asia/Kolkata,Europe/London", "--date", "2026-12-14", "--format", "json"]
        )
        self.assertEqual(code, 0, err)
        payload = json.loads(out)
        self.assertEqual(payload["days"][0]["date"], "2026-12-14")

    def test_utc_flag(self):
        code, out, err = self.run_cli(
            ["--zones", "Asia/Kolkata,Europe/London", "--date", "2026-12-14", "--utc"]
        )
        self.assertEqual(code, 0, err)
        self.assertIn("Same slots in UTC", out)

    def test_next_days(self):
        code, out, err = self.run_cli(
            ["--zones", "Asia/Kolkata,Europe/London", "--date", "2026-12-18", "--next", "3"]
        )
        self.assertEqual(code, 0, err)
        self.assertIn("Fri 18 Dec 2026", out)
        self.assertIn("Mon 21 Dec 2026", out)

    def test_no_overlap_notes_on_stderr(self):
        code, out, err = self.run_cli(
            ["--zones", "Yogesh=Asia/Kolkata,Ana=America/New_York", "--date", "2026-12-14", "--duration", "30"]
        )
        self.assertEqual(code, 0)
        self.assertIn("note:", err)

    def test_unknown_zone(self):
        code, out, err = self.run_cli(["--zones", "Mars/Olympus", "--date", "2026-12-14"])
        self.assertEqual(code, 2)
        self.assertIn("unknown timezone", err)

    def test_bad_work_window(self):
        code, out, err = self.run_cli(
            ["--zones", "Asia/Kolkata,Europe/London", "--date", "2026-12-14", "--work", "18-9"]
        )
        self.assertEqual(code, 2)
        self.assertIn("error:", err)

    def test_bad_duration(self):
        code, out, err = self.run_cli(
            ["--zones", "Asia/Kolkata,Europe/London", "--date", "2026-12-14", "--duration", "0"]
        )
        self.assertEqual(code, 2)
        self.assertIn("--duration", err)

    def test_bad_step(self):
        code, out, err = self.run_cli(
            ["--zones", "Asia/Kolkata,Europe/London", "--date", "2026-12-14", "--step", "0"]
        )
        self.assertEqual(code, 2)
        self.assertIn("--step", err)

    def test_bad_date(self):
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as caught:
                main(["--zones", "Asia/Kolkata", "--date", "next monday"])
        self.assertEqual(caught.exception.code, 2)

    def test_version_flag(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            with self.assertRaises(SystemExit) as caught:
                main(["--version"])
        self.assertEqual(caught.exception.code, 0)
        self.assertIn("slotfinder 1.0.0", out.getvalue())


if __name__ == "__main__":
    unittest.main()
