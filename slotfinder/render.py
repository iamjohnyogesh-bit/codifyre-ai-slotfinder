"""Render slot results as text, markdown or JSON."""

from __future__ import annotations

import datetime as dt
import json
from typing import List, Optional, Sequence

from . import __version__
from .slots import DayResult, Slot
from .zones import Participant, offset_label


def _zone_header(participants: Sequence[Participant]) -> str:
    parts = []
    for person in participants:
        parts.append(f"{person.label} ({person.zone_name}, {offset_label(person)})")
    return ", ".join(parts)


def _slot_line(slot: Slot, index: int) -> str:
    pieces = []
    for local in slot.locals:
        abbreviation = local.start.tzname() or ""
        pieces.append(f"{local.time_range} {abbreviation}".strip())
    return f"  {index}. {' | '.join(pieces)}   (comfort {slot.score:.0f}/100)"


def render_text(
    results: Sequence[DayResult],
    participants: Sequence[Participant],
    duration_min: int,
    work_start: float,
    work_end: float,
    step_min: int,
) -> str:
    lines: List[str] = [f"Codifyre AI slotfinder {__version__}"]
    lines.append(f"Zones:  {_zone_header(participants)}")
    lines.append(
        f"Rules:  {duration_min} min meeting, working window {work_start:g}:00-{work_end:g}:00 local, "
        f"{step_min} min steps"
    )
    if not results:
        lines.append("")
        lines.append("No days searched.")
        return "\n".join(lines)

    for result in results:
        lines.append("")
        if not result.slots:
            lines.append(f"{result.date:%a %d %b %Y}  -  {result.note or 'no slot'}")
            continue
        lines.append(f"{result.date:%a %d %b %Y}  ({len(result.slots)} slot{'s' if len(result.slots) != 1 else ''}, best first)")
        for index, slot in enumerate(result.slots, start=1):
            lines.append(_slot_line(slot, index))

    best = next((result for result in results if result.slots), None)
    if best is not None:
        lines.append("")
        lines.append(f"Recommended: {best.date:%a %d %b %Y}, {_plain(best.slots[0])}")
    return "\n".join(lines)


def _plain(slot: Slot) -> str:
    return ", ".join(f"{local.time_range} {local.start.tzname() or ''}".strip() for local in slot.locals)


def render_markdown(
    results: Sequence[DayResult],
    participants: Sequence[Participant],
    duration_min: int,
    work_start: float,
    work_end: float,
) -> str:
    lines: List[str] = ["# Meeting slots", ""]
    lines.append(f"**Zones:** {_zone_header(participants)}  ")
    lines.append(
        f"**Rules:** {duration_min} minute meeting inside {work_start:g}:00-{work_end:g}:00 local time"
    )
    lines.append("")

    header = ["#", *[f"{person.label} ({person.zone_name})" for person in participants], "UTC", "Comfort"]
    lines.append("| " + " | ".join(header) + " |")
    lines.append("|" + "|".join([" --- "] * len(header)) + "|")

    for result in results:
        if not result.slots:
            lines.append(f"| {result.date:%a %d %b} | " + " | ".join(["no slot"] + [""] * (len(header) - 2)) + " |")
            continue
        for index, slot in enumerate(result.slots, start=1):
            cells = [f"{result.date:%a %d %b} #{index}"]
            cells.extend(f"{local.time_range} {local.start.tzname() or ''}".strip() for local in slot.locals)
            cells.append(f"{slot.start_utc:%H:%M}-{slot.end_utc:%H:%M}")
            cells.append(f"{slot.score:.0f}/100")
            lines.append("| " + " | ".join(cells) + " |")
    lines.append("")
    return "\n".join(lines)


def render_json(results: Sequence[DayResult], participants: Sequence[Participant], duration_min: int) -> str:
    payload = {
        "participants": [
            {"label": person.label, "zone": person.zone_name, "offset": offset_label(person)}
            for person in participants
        ],
        "duration_minutes": duration_min,
        "days": [
            {
                "date": result.date.isoformat(),
                "note": result.note,
                "slots": [
                    {
                        "start_utc": slot.start_utc.isoformat(),
                        "end_utc": slot.end_utc.isoformat(),
                        "score": slot.score,
                        "locals": [
                            {
                                "label": local.label,
                                "zone": local.zone_name,
                                "start": local.start.isoformat(),
                                "end": local.end.isoformat(),
                            }
                            for local in slot.locals
                        ],
                    }
                    for slot in result.slots
                ],
            }
            for result in results
        ],
    }
    return json.dumps(payload, indent=2, ensure_ascii=False)
