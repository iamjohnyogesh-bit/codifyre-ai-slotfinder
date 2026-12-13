# Codifyre AI slotfinder

**Find the hours that actually work for everyone, before you send the invite.**

`slotfinder` takes a list of timezones and a meeting length and returns the slots
where every participant is inside their own working day, with the local time in
each zone. It accounts for daylight saving properly, so a slot in December is not
the same as a slot in July.

No dependencies. Python 3.9+ and the standard library (`zoneinfo`).

---

## Why this exists

Scheduling across three timezones is usually done by squinting at a world clock
and hoping. Then someone gets a 7am call, or the invite lands on a day that is
already full, or the slot only worked because London was still on BST.

The arithmetic is simple but easy to get wrong: the shared window is the
intersection of everyone's working day, converted to one clock. `slotfinder` does
that intersection, steps through it in 15-minute increments, keeps only the slots
where the whole meeting fits inside every working day, and ranks what is left by
how central the slot is in each person's day.

## Quickstart

```bash
git clone https://github.com/iamjohnyogesh-bit/codifyre-ai-slotfinder.git
cd codifyre-ai-slotfinder

# the next two weekdays that work for Bengaluru and London
python3 -m slotfinder \
  --zones "Yogesh=Asia/Kolkata,Priya=Europe/London" \
  --date 2026-12-14 --next 2 --duration 45
```

Zone names are IANA names (`Asia/Kolkata`, `Europe/London`, `America/New_York`).
Prefix a name with a label and `=` to show a person instead of a zone. Optional:
`pip install -e .` gives you a `slotfinder` console script.

## What the output looks like

```text
Codifyre AI slotfinder 1.0.0
Zones:  Yogesh (Asia/Kolkata, UTC+05:30), Priya (Europe/London, UTC+00:00)
Rules:  45 min meeting, working window 9:00-18:00 local, 15 min steps

Mon 14 Dec 2026  (3 slots, best first)
  1. 16:15-17:00 IST | 10:45-11:30 GMT   (comfort 39/100)
  2. 16:00-16:45 IST | 10:30-11:15 GMT   (comfort 39/100)
  3. 16:30-17:15 IST | 11:00-11:45 GMT   (comfort 39/100)

Tue 15 Dec 2026  (3 slots, best first)
  1. 16:15-17:00 IST | 10:45-11:30 GMT   (comfort 39/100)
  2. 16:00-16:45 IST | 10:30-11:15 GMT   (comfort 39/100)
  3. 16:30-17:15 IST | 11:00-11:45 GMT   (comfort 39/100)

Recommended: Mon 14 Dec 2026, 16:15-17:00 IST, 10:45-11:30 GMT
```

Three zones work the same way. New York, London and Berlin share only the early
New York afternoon:

```text
  1. 09:00-09:30 EST | 14:00-14:30 GMT | 15:00-15:30 CET   (comfort 50/100)
  2. 09:15-09:45 EST | 14:15-14:45 GMT | 15:15-15:45 CET   (comfort 48/100)

Recommended: Mon 14 Dec 2026, 09:00-09:30 EST, 14:00-14:30 GMT, 15:00-15:30 CET
```

When there is no common working hour at all, it says so instead of inventing one:

```text
Mon 14 Dec 2026  -  no slot where every timezone is inside working hours
note: these working days do not overlap at all; someone has to flex their hours.
```

## Options

| flag | meaning |
| --- | --- |
| `--zones` | required; comma separated zones, optionally `Label=Zone` |
| `--date YYYY-MM-DD` | day to search (default: today) |
| `--next N` | search the next N weekdays from `--date`, best day first |
| `--duration MIN` | meeting length in minutes (default 45) |
| `--work 9-18` | working window in each zone's local time (default `9-18`; `9:30-18:30` also works) |
| `--step MIN` | candidate step in minutes (default 15) |
| `--top N` | slots to show per day (default 5) |
| `--format text\|md\|json` | output format (default text) |
| `--utc` | also print the slots in UTC |

Exit codes: `0` the search ran (including when no slot exists), `2` a bad zone,
window or argument.

## How slots are chosen

1. Convert every participant's working day for that date into UTC and take the
   intersection. If the intersection is empty or shorter than the meeting, there
   is no slot.
2. Step through the intersection in `--step` minutes. A candidate is kept only if
   the whole meeting fits inside every participant's working window and stays on
   the same local date.
3. Score each survivor for **comfort**: how close the slot's midpoint sits to the
   midpoint of each person's working day, averaged across participants and
   expressed 0-100. A slot at 9:00 for someone whose day runs 9-18 scores low; a
   slot at 13:00 scores high.
4. Ties are common when the shared window is narrow, so the tie-break is the slot
   nearest the middle of that window, which is the fairest single answer.

Weekends are skipped by `--next`. Daylight saving is handled by `zoneinfo`, so
London is UTC in December and UTC+1 in July without any configuration.

## Project layout

```text
slotfinder/
  __init__.py     version
  __main__.py     python -m slotfinder
  cli.py          arguments, validation, exit codes
  zones.py        zone parsing, working windows, conversions
  slots.py        candidate generation, comfort scoring, day search
  render.py       text, markdown and JSON output
tests/
  test_zones.py    parsing, offsets, DST, weekdays
  test_slots.py    slot rules, scoring, overlap edges
  test_render.py   text, markdown and JSON output
  test_cli.py      end-to-end CLI behaviour
```

## Tests

52 unit and end-to-end tests on the standard library `unittest`:

```bash
python3 -m unittest discover -s tests -t . -v
```

## License

MIT. Copyright (c) 2026 Yogesh Ramasubbu. See [LICENSE](LICENSE).

---

Built by [Codifyre AI](https://github.com/iamjohnyogesh-bit).
