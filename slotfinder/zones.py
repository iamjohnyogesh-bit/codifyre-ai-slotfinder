"""Timezone handling for slotfinder: participants, working windows, conversions."""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from typing import List, Optional, Sequence, Tuple
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


class ZoneError(Exception):
    """Raised when a timezone name cannot be resolved or a spec is malformed."""


@dataclass(frozen=True)
class Participant:
    """One person in the scheduling problem."""

    label: str
    zone_name: str

    @property
    def tz(self) -> ZoneInfo:
        try:
            return ZoneInfo(self.zone_name)
        except (ZoneInfoNotFoundError, ValueError) as error:
            raise ZoneError(f"unknown timezone: {self.zone_name}") from error

    def local(self, moment: dt.datetime) -> dt.datetime:
        """Convert an aware UTC datetime to this participant's local time."""
        return moment.astimezone(self.tz)


def parse_zones(spec: str) -> List[Participant]:
    """Parse a zone list.

    Accepts ``"Asia/Kolkata,Europe/London"`` or labelled entries such as
    ``"Yogesh=Asia/Kolkata,Priya=Europe/London"``. Labels are optional and
    default to the zone name itself.
    """
    participants: List[Participant] = []
    for raw in spec.split(","):
        entry = raw.strip()
        if not entry:
            continue
        if "=" in entry:
            label, _, zone = entry.partition("=")
            label = label.strip() or zone.strip()
            zone = zone.strip()
        else:
            label = zone = entry
        if not zone:
            raise ZoneError(f"empty timezone in {entry!r}")
        participant = Participant(label=label, zone_name=zone)
        # Resolve now so a typo fails loudly instead of halfway through a report.
        _ = participant.tz
        participants.append(participant)
    if not participants:
        raise ZoneError("no timezones given")
    return participants


def parse_window(value: str) -> Tuple[float, float]:
    """Parse a working window like ``9-18`` or ``9:30-18:30`` into hours."""
    text = value.strip().replace("\u2013", "-")
    if "-" not in text:
        raise ZoneError(f"working window must look like 9-18, got {value!r}")
    start_text, _, end_text = text.partition("-")
    try:
        start = _to_hours(start_text)
        end = _to_hours(end_text)
    except ValueError as error:
        raise ZoneError(f"cannot read working window {value!r}") from error
    if end <= start:
        raise ZoneError("working window end must be after its start")
    return start, end


def _to_hours(text: str) -> float:
    text = text.strip()
    if ":" in text:
        hours, _, minutes = text.partition(":")
        return int(hours) + int(minutes) / 60.0
    return float(text)


def local_window(
    participant: Participant,
    day: dt.date,
    work_start: float,
    work_end: float,
) -> Tuple[dt.datetime, dt.datetime]:
    """UTC bounds of one participant's working day, as aware datetimes."""
    zone = participant.tz
    start_local = dt.datetime.combine(day, dt.time()) + dt.timedelta(hours=work_start)
    end_local = dt.datetime.combine(day, dt.time()) + dt.timedelta(hours=work_end)
    start = start_local.replace(tzinfo=zone).astimezone(dt.timezone.utc)
    end = end_local.replace(tzinfo=zone).astimezone(dt.timezone.utc)
    return start, end


def utc_window(
    participants: Sequence[Participant],
    day: dt.date,
    work_start: float,
    work_end: float,
) -> Tuple[dt.datetime, dt.datetime]:
    """Union of every participant's working day, in UTC."""
    windows = [local_window(person, day, work_start, work_end) for person in participants]
    return min(start for start, _ in windows), max(end for _, end in windows)


def offset_label(participant: Participant, moment: Optional[dt.datetime] = None) -> str:
    """UTC offset for this participant at a moment, e.g. ``UTC+05:30``."""
    reference = moment or dt.datetime.now(dt.timezone.utc)
    delta = participant.local(reference).utcoffset() or dt.timedelta(0)
    total_minutes = int(delta.total_seconds() // 60)
    sign = "+" if total_minutes >= 0 else "-"
    hours, minutes = divmod(abs(total_minutes), 60)
    return f"UTC{sign}{hours:02d}:{minutes:02d}"


def is_weekday(day: dt.date) -> bool:
    return day.weekday() < 5


def next_weekdays(start: dt.date, count: int) -> List[dt.date]:
    """The next ``count`` weekdays starting at ``start`` (inclusive)."""
    days: List[dt.date] = []
    day = start
    while len(days) < count:
        if is_weekday(day):
            days.append(day)
        day += dt.timedelta(days=1)
    return days
