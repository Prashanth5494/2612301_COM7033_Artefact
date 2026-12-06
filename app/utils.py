# PRASHANTH NENAVATH
# STUDENT ID-2612301
"""Small helpers for time handling and display.

All times are stored in UTC as ISO 8601 text. This avoids confusion when the
clocks change, and the same value sorts correctly as text in SQLite. Times are
converted to UK local time only when they are shown on a page.
"""

from datetime import datetime, timezone
from zoneinfo import ZoneInfo


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def to_iso(moment: datetime) -> str:
    """Store a datetime as UTC text, to the second."""
    return moment.astimezone(timezone.utc).replace(microsecond=0).isoformat()


def now_iso() -> str:
    return to_iso(utc_now())


def parse_iso(value: str | None) -> datetime | None:
    if not value:
        return None
    moment = datetime.fromisoformat(value)
    if moment.tzinfo is None:  # older rows written without a zone are UTC
        moment = moment.replace(tzinfo=timezone.utc)
    return moment


def format_local(value: str | None, tz_name: str = "Europe/London", with_time: bool = True) -> str:
    """Turn stored UTC text into a friendly local string, e.g. '06 Dec 2026, 18:30'."""
    moment = parse_iso(value)
    if moment is None:
        return ""
    local = moment.astimezone(ZoneInfo(tz_name))
    return local.strftime("%d %b %Y, %H:%M" if with_time else "%d %b %Y")
