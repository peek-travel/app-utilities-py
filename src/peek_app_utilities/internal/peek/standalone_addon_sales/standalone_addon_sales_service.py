"""Read operations for ``SoldItem`` sales — standalone retail/POS items, booking
add-ons, and charges (display id ``SI-…``). These are a separate ``Sale`` type
from ``Booking``, so they are read here rather than via ``BookingService``.

Obtain an instance via ``PeekAccessService.get_standalone_addon_sales_service()``.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Final

from peek_app_utilities.internal.peek.gateway_endpoints import SALES_ENDPOINT
from peek_app_utilities.internal.peek.graphql_client import GraphQLBody, GraphQLClient
from peek_app_utilities.internal.peek.search_date_range import validate_search_range
from peek_app_utilities.internal.peek.standalone_addon_sales.standalone_addon_sale_converter import (
    from_sold_item_node,
)
from peek_app_utilities.internal.peek.standalone_addon_sales.standalone_addon_sale_queries import (
    SoldItemEdge,
    build_standalone_addon_sales_query,
    build_standalone_addon_sales_variables,
)
from peek_app_utilities.models.peek.standalone_addon_sale import StandaloneAddOnSale

DEFAULT_PAGE_SIZE: Final = 50
"""Default page size for cursor-paginated ``SoldItem`` sales."""


@dataclass(frozen=True, slots=True, kw_only=True)
class StandaloneAddOnTimeRangeSearch:
    """Parameters for a :meth:`StandaloneAddOnSalesService.search_by_time_range` read."""

    start: str
    """Inclusive start, ISO-8601 (matches the ``BookingService`` time-range input)."""
    end: str
    """Inclusive end, ISO-8601. The span from ``start`` to ``end`` must not exceed
    28 days (same cap as ``BookingService``)."""


class StandaloneAddOnSalesService:
    """Reads ``SoldItem`` sales (standalone retail/POS, booking add-ons, and
    charges) by purchase-date range. Primary-guest PII is requested only when the
    service was created with ``full_customer_access``. Obtain via
    ``PeekAccessService.get_standalone_addon_sales_service()``."""

    def __init__(
        self,
        client: GraphQLClient,
        *,
        full_customer_access: bool,
        page_size: int | None = None,
    ) -> None:
        self._client = client
        self._full_customer_access = full_customer_access
        self._page_size = page_size if page_size is not None else DEFAULT_PAGE_SIZE

    async def search_by_time_range(
        self, search: StandaloneAddOnTimeRangeSearch
    ) -> list[StandaloneAddOnSale]:
        """Returns every standalone retail/POS and add-on item sale **purchased** in
        the range, paging through all results. A standalone sale has
        ``for_booking_id is None``; an add-on carries the parent ``B-…`` — partition
        client-side if you need them split.

        :raises InvalidInputError: when ``start``/``end`` are not valid datetimes,
            the start day is not before the end day, or the span exceeds 28 days —
            validated before any request
        """
        start, end = validate_search_range(search.start, search.end)
        query = build_standalone_addon_sales_query(self._full_customer_access)
        results: list[StandaloneAddOnSale] = []
        after: str | None = None

        # Cursor pagination is inherently sequential: each page yields the next cursor.
        while True:
            body: GraphQLBody = await self._client.request(
                SALES_ENDPOINT,
                query,
                build_standalone_addon_sales_variables(
                    start_date_time=start,
                    end_date_time=end,
                    after=after,
                    page_size=self._page_size,
                ),
            )
            sales: Mapping[str, Any] = (body.get("data") or {}).get("sales") or {}
            edges: list[SoldItemEdge] = sales.get("edges") or []
            for edge in edges:
                results.append(from_sold_item_node(edge.get("node") or {}))

            page_info = sales.get("pageInfo") or {}
            if page_info.get("hasNextPage") and page_info.get("endCursor"):
                after = page_info["endCursor"]
            else:
                break

        return results
