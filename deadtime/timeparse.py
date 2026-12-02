"""Small, strict time parser. Standard library only, Python 3.9 or newer.

Why not datetime.fromisoformat? On Python 3.9 it rejects a trailing Z and many
common shapes, and the kit must behave the same on every supported Python.

Accepted shapes (examples):
    2026-03-03                      date only, read as 00:00
    2026-03-03 09:05                space or T between date and time
    2026-03-03T09:05:30             seconds are optional
    2026-03-03T09:05:30.250         fractions are optional
    2026-03-03T09:05:30Z            Z means UTC
    2026-03-03T09:05:30+05:30       fixed offset (also +0530 or +05)

A time with no offset is read in the team's own time zone, given as a fixed
offset such as +05:30. Named zones (like Asia/Kolkata) are not supported on
purpose: they need extra data that some systems do not have. Dates written with
slashes (03/04/2026) are refused because nobody can tell day from month.
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from typing import Optional

UTC = timezone.utc


class TimeParseError(ValueError):
    """Raised with a plain sentence that says what to fix."""


_MISSING = {"", "null", "none", "n/a", "na", "?", "missing", "unknown"}

_PATTERN = re.compile(
    r"^(\d{4})-(\d{1,2})-(\d{1,2})"
    r"(?:[T ]+(\d{1,2}):(\d{2})(?::(\d{2})(?:[.,](\d{1,6}))?)?)?"
    r"\s*(Z|z|[+-]\d{2}(?::?\d{2})?)?$"
)
_OFFSET = re.compile(r"^(Z|z|[+-])(\d{2})?(?::?(\d{2}))?$")


def parse_offset(text: str) -> timedelta:
    """Turn '+05:30', '-0500', '+01' or 'Z' into a timedelta."""
    raw = (text or "").strip()
    if not raw:
        return timedelta(0)
    m = _OFFSET.match(raw)
    if not m or (m.group(1) in "+-" and m.group(2) is None):
        raise TimeParseError(
            "Time zone '%s' is not a fixed offset. Use a form like +05:30, -0500 or Z. "
            "Named zones are not supported." % raw
        )
    if m.group(1) in "Zz":
        return timedelta(0)
    hours = int(m.group(2))
    minutes = int(m.group(3) or 0)
    if hours > 14 or minutes > 59:
        raise TimeParseError("Time zone offset '%s' is out of range." % raw)
    delta = timedelta(hours=hours, minutes=minutes)
    return -delta if m.group(1) == "-" else delta


def is_missing(text: Optional[str]) -> bool:
    return text is None or text.strip().lower() in _MISSING


def parse_time(text: Optional[str], default_offset: timedelta = timedelta(0)) -> Optional[datetime]:
    """Parse one time. Returns None for a missing value, a UTC datetime otherwise."""
    if is_missing(text):
        return None
    raw = text.strip()
    if "/" in raw or re.match(r"^\d{1,2}\.\d{1,2}\.\d{2,4}", raw):
        raise TimeParseError(
            "'%s' is ambiguous (day first or month first?). Write it as YYYY-MM-DD HH:MM." % raw
        )
    m = _PATTERN.match(raw)
    if not m:
        raise TimeParseError("Cannot read the time '%s'. Use YYYY-MM-DD HH:MM." % raw)
    year, month, day, hour, minute, second, frac, zone = m.groups()
    if zone and hour is None:
        raise TimeParseError("'%s' has a time zone but no time of day." % raw)
    micro = int((frac or "0").ljust(6, "0")) if frac else 0
    try:
        naive = datetime(
            int(year), int(month), int(day),
            int(hour or 0), int(minute or 0), int(second or 0), micro,
        )
    except ValueError as exc:
        raise TimeParseError("'%s' is not a real date or time (%s)." % (raw, exc))
    offset = parse_offset(zone) if zone else default_offset
    return (naive - offset).replace(tzinfo=UTC)


def format_utc(moment: datetime) -> str:
    """Always the same shape: 2026-03-03T09:05:30Z."""
    return moment.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def local_naive(moment: datetime, offset: timedelta) -> datetime:
    """The wall clock at the team's offset, without a zone attached."""
    return (moment + offset).replace(tzinfo=None)
