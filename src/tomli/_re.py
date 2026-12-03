# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2021 Taneli Hukkinen
# Licensed to PSF under a Contributor Agreement.

from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone
from functools import lru_cache
import re

# Groups: hour, minute, optional second, optional fraction cut to microseconds.
_TIME = r"([01][0-9]|2[0-3]):([0-5][0-9])(?::([0-5][0-9])(?:\.([0-9]{1,6})[0-9]*)?)?"


def _digits(charset: str) -> str:
    return f"{charset}(?:_?{charset})*"


_DEC = _digits("[0-9]")
# A float has a non-empty group 1 (fraction, exponent) or a group 2.
RE_NUMBER = re.compile(
    f"0(?:x{_digits('[0-9A-Fa-f]')}|b{_digits('[01]')}|o{_digits('[0-7]')})"
    rf"|[+-]?(?:0|[1-9](?:_?[0-9])*)((?:\.{_DEC})?(?:[eE][+-]?{_DEC})?)"
    "|[+-]?(inf|nan)"
)
RE_LOCALTIME = re.compile(_TIME)
RE_DATETIME = re.compile(
    "([0-9]{4})-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])"
    f"(?:[Tt ]{_TIME}(?:([Zz])|([+-])([01][0-9]|2[0-3]):([0-5][0-9]))?)?"
)
# The next character that cannot be taken literally in a basic string.
RE_BASIC_SPECIAL = re.compile('["\\\\\x00-\x08\n-\x1f\x7f]')
RE_MULTILINE_SPECIAL = re.compile('["\\\\\x00-\x08\x0b-\x1f\x7f]')


def to_time(hour: str, minute: str, sec: str | None, fraction: str | None) -> time:
    return time(
        int(hour), int(minute), int(sec or 0), int((fraction or "").ljust(6, "0"))
    )


@lru_cache(maxsize=None)
def cached_tz(hour: str, minute: str, sign: str) -> timezone:
    return timezone(timedelta(hours=int(sign + hour), minutes=int(sign + minute)))


def to_datetime(match: re.Match[str]) -> datetime | date:
    """Raises ValueError for a day that does not exist."""
    year, month, day, hour, minute, sec, fraction, zulu, sign, tz_hour, tz_minute = (
        match.groups()
    )
    day_ = date(int(year), int(month), int(day))
    if hour is None:
        return day_
    tz = cached_tz(tz_hour, tz_minute, sign) if sign else timezone.utc if zulu else None
    return datetime.combine(day_, to_time(hour, minute, sec, fraction), tz)
