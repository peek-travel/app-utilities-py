"""Tests for the shared time-range search validation/normalization."""

from __future__ import annotations

import pytest

from peek_app_utilities.errors import InvalidInputError
from peek_app_utilities.internal.peek.search_date_range import (
    MAX_SEARCH_RANGE_DAYS,
    normalize_search_date,
    validate_search_range,
)


class TestNormalizeSearchDate:
    def test_date_only_becomes_midnight(self):
        assert normalize_search_date("2026-01-02") == "2026-01-02T00:00:00"

    def test_naive_datetime_keeps_wall_clock_and_drops_millis(self):
        assert normalize_search_date("2026-01-02T10:30:45.123") == "2026-01-02T10:30:45"

    def test_naive_datetime_defaults_missing_seconds(self):
        assert normalize_search_date("2026-01-02T10:30") == "2026-01-02T10:30:00"

    def test_z_offset_resolves_to_utc(self):
        assert normalize_search_date("2026-01-02T00:00:00Z") == "2026-01-02T00:00:00"

    def test_positive_offset_converts_to_utc(self):
        # 10:00 at +02:00 is 08:00 UTC.
        assert normalize_search_date("2026-01-02T10:00:00+02:00") == "2026-01-02T08:00:00"

    def test_negative_offset_without_colon_converts_to_utc(self):
        # 22:00 at -0500 is 03:00 UTC the next day.
        assert normalize_search_date("2026-01-02T22:00:00-0500") == "2026-01-03T03:00:00"

    @pytest.mark.parametrize(
        "value", ["", "nope", "2026-13-01", "2026-02-30", "2026-01-02T25:00:00"]
    )
    def test_rejects_impossible_or_unparseable_dates(self, value: str):
        with pytest.raises(InvalidInputError) as exc:
            normalize_search_date(value, "start")
        assert exc.value.code == "INVALID_DATE"
        assert exc.value.field == "start"


class TestValidateSearchRange:
    def test_returns_normalized_bounds(self):
        assert validate_search_range("2026-01-01T00:00:00Z", "2026-01-10") == (
            "2026-01-01T00:00:00",
            "2026-01-10T00:00:00",
        )

    def test_rejects_same_day_range(self):
        with pytest.raises(InvalidInputError) as exc:
            validate_search_range("2026-01-01", "2026-01-01")
        assert exc.value.code == "INVALID_DATE_RANGE"
        assert exc.value.field == "range"

    def test_rejects_start_after_end(self):
        with pytest.raises(InvalidInputError) as exc:
            validate_search_range("2026-02-01", "2026-01-01")
        assert exc.value.code == "INVALID_DATE_RANGE"

    def test_allows_exactly_the_max_span(self):
        start, end = validate_search_range("2026-01-01", f"2026-01-{1 + MAX_SEARCH_RANGE_DAYS:02d}")
        assert start == "2026-01-01T00:00:00"
        assert end == f"2026-01-{1 + MAX_SEARCH_RANGE_DAYS:02d}T00:00:00"

    def test_rejects_a_span_over_the_max(self):
        with pytest.raises(InvalidInputError) as exc:
            validate_search_range("2026-01-01T00:00:00", "2026-01-30T00:00:01")
        assert exc.value.code == "DATE_RANGE_TOO_LARGE"
        assert exc.value.field == "range"
