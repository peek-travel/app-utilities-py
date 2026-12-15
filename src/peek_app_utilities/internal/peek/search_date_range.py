"""Shared validation + normalization for time-range sale searches. Both
``BookingService`` and ``StandaloneAddOnSalesService`` read by a ``start``/``end``
range; this module enforces the same rules once and emits a canonical datetime
the gateway accepts.

Rules (all raise :class:`InvalidInputError` before any request):

- each bound is a real date-only (``YYYY-MM-DD``) or ISO datetime; impossible
  calendar dates (e.g. ``2026-02-30``) are rejected (``INVALID_DATE``);
- the start day must be strictly before the end day, compared at day
  granularity (``INVALID_DATE_RANGE``);
- the span must not exceed :data:`MAX_SEARCH_RANGE_DAYS` (``DATE_RANGE_TOO_LARGE``).

Normalization strips milliseconds and, when the input carries a timezone offset
(or ``Z``), converts to UTC; a naive datetime keeps its wall-clock. The
canonical output is ``YYYY-MM-DDTHH:mm:ss``.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime, timedelta, timezone
from typing import Final

from peek_app_utilities.errors import InvalidInputError

MAX_SEARCH_RANGE_DAYS: Final = 28
"""Maximum span, in days, allowed for a time-range sale search."""

CODE_INVALID_DATE: Final = "INVALID_DATE"
CODE_INVALID_RANGE: Final = "INVALID_DATE_RANGE"
CODE_RANGE_TOO_LARGE: Final = "DATE_RANGE_TOO_LARGE"

_DATE_ONLY_RE: Final = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")
_DATETIME_RE: Final = re.compile(
    r"^(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2})(?::(\d{2}))?(?:\.\d+)?(Z|[+-]\d{2}:?\d{2})?$"
)


def _is_real_date(y: int, mo: int, d: int) -> bool:
    """True when y-mo-d (1-based month) is a real calendar date."""
    if mo < 1 or mo > 12 or d < 1 or d > 31:
        return False
    try:
        datetime(y, mo, d)
    except ValueError:
        return False
    return True


def _invalid_date(field: str) -> InvalidInputError:
    return InvalidInputError(
        f"{field} must be a valid date (YYYY-MM-DD) or ISO datetime",
        field=field,
        code=CODE_INVALID_DATE,
    )


def _offset_timezone(offset: str) -> timezone:
    """Builds a :class:`datetime.timezone` from ``Z`` or ``±HH:MM`` / ``±HHMM``."""
    if offset == "Z":
        return UTC
    sign = 1 if offset[0] == "+" else -1
    digits = offset[1:].replace(":", "")
    hours = int(digits[0:2])
    minutes = int(digits[2:4])
    return timezone(sign * timedelta(hours=hours, minutes=minutes))


def normalize_search_date(value: str, field: str = "date") -> str:
    """Normalizes a date-only or ISO datetime to canonical ``YYYY-MM-DDTHH:mm:ss``
    (milliseconds stripped; offset/``Z`` converted to UTC, naive kept). Raises
    :class:`InvalidInputError` ``INVALID_DATE`` on an unparseable or impossible
    date."""
    raw = (value or "").strip()

    date_only = _DATE_ONLY_RE.match(raw)
    if date_only:
        y, mo, d = date_only.groups()
        if not _is_real_date(int(y), int(mo), int(d)):
            raise _invalid_date(field)
        return f"{y}-{mo}-{d}T00:00:00"

    dt = _DATETIME_RE.match(raw)
    if not dt:
        raise _invalid_date(field)
    y, mo, d, h, mi, s, offset = dt.groups()
    second = int(s) if s else 0
    if not _is_real_date(int(y), int(mo), int(d)) or int(h) > 23 or int(mi) > 59 or second > 59:
        raise _invalid_date(field)

    if offset:
        # Carries a timezone — resolve to the UTC instant and emit UTC components.
        instant = datetime(
            int(y), int(mo), int(d), int(h), int(mi), second, tzinfo=_offset_timezone(offset)
        ).astimezone(UTC)
        return instant.strftime("%Y-%m-%dT%H:%M:%S")

    # Naive datetime — keep the wall-clock, just drop any milliseconds.
    return f"{y}-{mo}-{d}T{h}:{mi}:{second:02d}"


def validate_search_range(start: str, end: str) -> tuple[str, str]:
    """Validates and normalizes a search range, returning canonical
    ``(start, end)``. Enforces real dates, strict start-day-before-end-day
    ordering, and the :data:`MAX_SEARCH_RANGE_DAYS` span cap. Raises
    :class:`InvalidInputError`."""
    normalized_start = normalize_search_date(start, "start")
    normalized_end = normalize_search_date(end, "end")

    # Day granularity: the start day must be strictly before the end day.
    if normalized_start[:10] >= normalized_end[:10]:
        raise InvalidInputError(
            "start date must be before end date", field="range", code=CODE_INVALID_RANGE
        )

    # Compare spans as instants (normalized values carry no offset).
    span = datetime.fromisoformat(normalized_end) - datetime.fromisoformat(normalized_start)
    if span > timedelta(days=MAX_SEARCH_RANGE_DAYS):
        raise InvalidInputError(
            f"search range must not exceed {MAX_SEARCH_RANGE_DAYS} days",
            field="range",
            code=CODE_RANGE_TOO_LARGE,
        )

    return normalized_start, normalized_end
