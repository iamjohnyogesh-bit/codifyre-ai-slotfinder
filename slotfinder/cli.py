"""Command line entry point for slotfinder."""

from __future__ import annotations

import argparse
import datetime as dt
import sys
from typing import List, Optional, Sequence

from . import __version__
from .render import render_json, render_markdown, render_text
from .slots import DayResult, describe_overlap, find_best, find_slots
from .zones import ZoneError, parse_window, parse_zones

PROG = "slotfinder"


def _parse_date(value: str) -> dt.date:
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%Y/%m/%d"):
        try:
            return dt.datetime.strptime(value.strip(), fmt).date()
        except ValueError:
            continue
    raise argparse.ArgumentTypeError(f"not a date: {value!r} (use YYYY-MM-DD)")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=PROG,
        description="Find meeting slots that land inside everyone's working day, across timezones.",
        epilog='Example: slotfinder --zones "Yogesh=Asia/Kolkata,Priya=Europe/London" --date 2026-12-14 --duration 45',
    )
    parser.add_argument("--version", action="version", version=f"{PROG} {__version__}")
    parser.add_argument(
        "--zones",
        required=True,
        help='comma separated timezones, optionally labelled: "Asia/Kolkata,Europe/London" or "Yogesh=Asia/Kolkata,Priya=Europe/London"',
    )
    parser.add_argument("--date", type=_parse_date, default=None, help="day to search (default: today)")
    parser.add_argument("--next", dest="days", type=int, default=None, help="search this many weekdays from --date")
    parser.add_argument("--duration", type=int, default=45, help="meeting length in minutes (default 45)")
    parser.add_argument("--work", default="9-18", help='working window in local time (default "9-18")')
    parser.add_argument("--step", type=int, default=15, help="candidate step in minutes (default 15)")
    parser.add_argument("--top", type=int, default=5, help="slots to show per day (default 5)")
    parser.add_argument("--format", default="text", choices=("text", "md", "json"), help="output format (default text)")
    parser.add_argument("--utc", action="store_true", help="also show each slot in UTC")
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(list(sys.argv[1:] if argv is None else argv))

    if args.duration <= 0:
        print("error: --duration must be positive", file=sys.stderr)
        return 2
    if args.step <= 0:
        print("error: --step must be positive", file=sys.stderr)
        return 2
    if args.top <= 0:
        print("error: --top must be positive", file=sys.stderr)
        return 2
    if args.days is not None and args.days <= 0:
        print("error: --next must be positive", file=sys.stderr)
        return 2

    try:
        participants = parse_zones(args.zones)
        work_start, work_end = parse_window(args.work)
    except ZoneError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2

    day = args.date or dt.date.today()

    if args.days:
        results = find_best(
            participants,
            day,
            days=args.days,
            duration_min=args.duration,
            work_start=work_start,
            work_end=work_end,
            step_min=args.step,
            top=args.top,
        )
    else:
        results = [
            find_slots(
                participants,
                day,
                duration_min=args.duration,
                work_start=work_start,
                work_end=work_end,
                step_min=args.step,
                top=args.top,
            )
        ]

    if args.format == "json":
        print(render_json(results, participants, args.duration))
    elif args.format == "md":
        print(render_markdown(results, participants, args.duration, work_start, work_end))
    else:
        text = render_text(results, participants, args.duration, work_start, work_end, args.step)
        print(text)
        if args.utc:
            _print_utc(results)

    if not any(result.slots for result in results):
        overlap_start, overlap_end = describe_overlap(participants, day, work_start, work_end)
        if overlap_start is None:
            print(
                "note: these working days do not overlap at all; someone has to flex their hours.",
                file=sys.stderr,
            )
        else:
            print(
                f"note: the working days overlap for only "
                f"{int((overlap_end - overlap_start).total_seconds() // 60)} minutes, "
                "which is less than the meeting length.",
                file=sys.stderr,
            )
        return 0
    return 0


def _print_utc(results: Sequence[DayResult]) -> None:
    print()
    print("Same slots in UTC")
    for result in results:
        for index, slot in enumerate(result.slots, start=1):
            print(f"  {result.date:%a %d %b} #{index}  {slot.start_utc:%H:%M}-{slot.end_utc:%H:%M} UTC")


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
