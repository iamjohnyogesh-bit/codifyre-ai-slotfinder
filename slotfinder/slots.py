"""Find meeting slots that work in every participant's working day."""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from typing import List, Optional, Sequence, Tuple

from .zones import Participant, is_weekday, local_window, next_weekdays, utc_window


@dataclass
class LocalSlot:
    """The slot as one participant experiences it."""

    label: str
    zone_name: str
    start: dt.datetime
    end: dt.datetime

    @property
    def time_range(self) -> str:
        return f"{self.start:%H:%M}-{self.end:%H:%M}"


@dataclass
class Slot:
    """One candidate meeting slot, in UTC and per participant."""

    start_utc: dt.datetime
    end_utc: dt.datetime
    locals: List[LocalSlot] = field(default_factory=list)
    score: float = 0.0  # 0-100 comfort: how central the slot is in each working day

    @property
    def date(self) -> dt.date:
        return self.start_utc.date()

    @property
    def duration_minutes(self) -> int:
        return int((self.end_utc - self.start_utc).total_seconds() // 60)


@dataclass
class DayResult:
    """Every usable slot on one day, best first."""

    date: dt.date
    slots: List[Slot] = field(default_factory=list)
    note: str = ""

    @property
    def best(self) -> Optional[Slot]:
        return self.slots[0] if self.slots else None


def _centrality(local_start: dt.datetime, duration_min: int, work_start: float, work_end: float) -> float:
    """How central the slot sits inside the working day: 1 is dead centre, 0 is the edge."""
    window_span = work_end - work_start
    if window_span <= 0:
        return 0.0
    centre = (work_start + work_end) / 2.0
    start_hours = local_start.hour + local_start.minute / 60.0
    slot_centre = start_hours + (duration_min / 60.0) / 2.0
    distance = abs(slot_centre - centre)
    return max(0.0, 1.0 - distance / (window_span / 2.0))


def find_slots(
    participants: Sequence[Participant],
    day: dt.date,
    duration_min: int = 45,
    work_start: float = 9.0,
    work_end: float = 18.0,
    step_min: int = 15,
    top: int = 5,
) -> DayResult:
    """All slots on one day where every participant is inside working hours."""
    if duration_min <= 0:
        raise ValueError("duration must be positive")
    if step_min <= 0:
        raise ValueError("step must be positive")
    if not is_weekday(day):
        return DayResult(date=day, slots=[], note="weekend")

    duration = dt.timedelta(minutes=duration_min)
    start_utc, end_utc = utc_window(participants, day, work_start, work_end)
    windows = {person.zone_name: local_window(person, day, work_start, work_end) for person in participants}

    candidates: List[Slot] = []
    cursor = start_utc
    step = dt.timedelta(minutes=step_min)
    while cursor + duration <= end_utc:
        slot_locals: List[LocalSlot] = []
        comfort: List[float] = []
        fits = True
        for person in participants:
            local_start = person.local(cursor)
            local_end = person.local(cursor + duration)
            window_start, window_end = windows[person.zone_name]
            if local_start.date() != day:
                fits = False
                break
            if local_start < person.local(window_start) or local_end > person.local(window_end):
                fits = False
                break
            comfort.append(_centrality(local_start, duration_min, work_start, work_end))
            slot_locals.append(
                LocalSlot(
                    label=person.label,
                    zone_name=person.zone_name,
                    start=local_start,
                    end=local_end,
                )
            )
        if fits:
            candidates.append(
                Slot(
                    start_utc=cursor,
                    end_utc=cursor + duration,
                    locals=slot_locals,
                    score=round(100.0 * sum(comfort) / len(comfort), 1) if comfort else 0.0,
                )
            )
        cursor += step

    if not candidates:
        return DayResult(
            date=day,
            slots=[],
            note="no slot where every timezone is inside working hours",
        )

    # Ties are common because the shared window is fixed; prefer the slot nearest
    # the middle of that window, which is the fairest point for everyone.
    centre = start_utc + (end_utc - start_utc) / 2
    candidates.sort(key=lambda slot: (-slot.score, abs(slot.start_utc - centre), slot.start_utc))
    return DayResult(date=day, slots=candidates[:top])


def find_best(
    participants: Sequence[Participant],
    start_date: dt.date,
    days: int = 5,
    duration_min: int = 45,
    work_start: float = 9.0,
    work_end: float = 18.0,
    step_min: int = 15,
    top: int = 5,
) -> List[DayResult]:
    """Search several weekdays and return one result per day, best day first."""
    results: List[DayResult] = []
    for day in next_weekdays(start_date, days):
        results.append(
            find_slots(
                participants,
                day,
                duration_min=duration_min,
                work_start=work_start,
                work_end=work_end,
                step_min=step_min,
                top=top,
            )
        )
    results.sort(key=lambda result: (-(result.best.score if result.best else -1.0), result.date))
    return results


def describe_overlap(
    participants: Sequence[Participant],
    day: dt.date,
    work_start: float = 9.0,
    work_end: float = 18.0,
) -> Tuple[Optional[dt.datetime], Optional[dt.datetime]]:
    """The raw overlap of everyone's working day in UTC, ignoring slot length."""
    windows = [local_window(person, day, work_start, work_end) for person in participants]
    latest_start = max(start for start, _ in windows)
    earliest_end = min(end for _, end in windows)
    if latest_start >= earliest_end:
        return None, None
    return latest_start, earliest_end
