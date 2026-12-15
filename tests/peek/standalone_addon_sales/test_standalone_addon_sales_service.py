"""Tests for the StandaloneAddOnSalesService."""

from __future__ import annotations

from typing import Any, cast

import pytest

from peek_app_utilities.errors import InvalidInputError
from peek_app_utilities.internal.peek.graphql_client import GraphQLClient
from peek_app_utilities.internal.peek.standalone_addon_sales.standalone_addon_sales_service import (
    StandaloneAddOnSalesService,
    StandaloneAddOnTimeRangeSearch,
)
from tests.conftest import FakeGraphQLClient


def node(display_id: str, id_: str, for_booking_id: str | None = None) -> dict[str, Any]:
    return {
        "displayId": display_id,
        "id": id_,
        "forBookingId": for_booking_id,
        "reservationStatus": "CONFIRMED",
        "purchasedAt": "2026-01-02T10:00:00",
        "purchasedAtUtc": "2026-01-02T18:00:00",
    }


def page(nodes: list[dict[str, Any]], end_cursor: str | None = None) -> dict[str, Any]:
    return {
        "sales": {
            "pageInfo": {"hasNextPage": end_cursor is not None, "endCursor": end_cursor},
            "edges": [{"node": n} for n in nodes],
        }
    }


def make_service(gql: FakeGraphQLClient, *, full_customer_access: bool = False):
    return StandaloneAddOnSalesService(
        cast("GraphQLClient", gql), full_customer_access=full_customer_access
    )


RANGE = StandaloneAddOnTimeRangeSearch(start="2026-01-01", end="2026-01-29")


async def test_pages_through_all_results(gql: FakeGraphQLClient):
    gql.queue(page([node("SI-1", "si_1")], end_cursor="c1"))
    gql.queue(page([node("SI-2", "si_2", for_booking_id="B-9")]))
    sales = await make_service(gql).search_by_time_range(RANGE)

    assert [s.display_id for s in sales] == ["SI-1", "SI-2"]
    assert sales[0].for_booking_id is None
    assert sales[1].for_booking_id == "B-9"
    assert gql.calls[1].variables["after"] == "c1"


async def test_sends_the_normalized_purchase_range_and_sold_item_types(gql: FakeGraphQLClient):
    gql.queue(page([]))
    await make_service(gql).search_by_time_range(RANGE)
    variables_filter = gql.calls[0].variables["filter"]
    assert variables_filter["purchasedAtRangeUtc"] == "[2026-01-01T00:00:00,2026-01-29T00:00:00]"
    assert variables_filter["types"] == ["TOP_LEVEL_ITEM", "ITEM", "CHARGE"]
    # Deliberately spare: never a bookingFilter or primaryGuestEmail.
    assert "bookingFilter" not in variables_filter
    assert "primaryGuestEmail" not in variables_filter


async def test_omits_primary_guest_without_full_customer_access(gql: FakeGraphQLClient):
    gql.queue(page([]))
    await make_service(gql, full_customer_access=False).search_by_time_range(RANGE)
    assert "primaryGuest" not in gql.calls[0].query


async def test_requests_primary_guest_under_full_customer_access(gql: FakeGraphQLClient):
    gql.queue(page([]))
    await make_service(gql, full_customer_access=True).search_by_time_range(RANGE)
    assert "primaryGuest" in gql.calls[0].query


async def test_validates_the_range_before_any_request(gql: FakeGraphQLClient):
    with pytest.raises(InvalidInputError) as exc:
        await make_service(gql).search_by_time_range(
            StandaloneAddOnTimeRangeSearch(start="2026-01-01", end="2026-01-01")
        )
    assert exc.value.code == "INVALID_DATE_RANGE"
    assert gql.calls == []
