"""Raw Peek GraphQL query, variables, and response shape for ``SoldItem`` sales
(standalone retail/POS items, booking add-ons, and charges — display id
``SI-…``). Internal.

Reuses the shared ``sales(...)`` envelope from the bookings module; only the
node body (the ``... on SoldItem`` selection) differs.
"""

from __future__ import annotations

from typing import Any, Final, TypedDict

from peek_app_utilities.internal.peek.bookings.booking_queries import build_sales_query

SOLD_ITEM_TYPES: Final = ("TOP_LEVEL_ITEM", "ITEM", "CHARGE")
"""The ``SoldItem`` sale types, mapped to the ES ``sale_type`` term:

- ``TOP_LEVEL_ITEM`` — a standalone retail/POS sale with its own order,
- ``ITEM`` — an add-on item on a booking,
- ``CHARGE`` — an additional/damage/fuel charge.

Memberships (``M-``) and gift cards (``GC-``) are different sale types and are
out of scope here."""

_PRIMARY_GUEST_PII_FIELDS: Final = "primaryGuest { name email phone }"


def _build_sold_item_fields(full_customer_access: bool) -> str:
    """Builds the ``SoldItem`` node selection. The primary-guest block is PII and
    is requested only under ``full_customer_access``; without it those fields come
    back absent (→ ``""``/``None`` in the converter)."""
    return f"""
    ... on SoldItem {{
      displayId
      id
      legacyId
      forBookingId
      reservationStatus
      purchasedAt
      purchasedAtUtc
      itemSnapshot {{ id legacyId name }}
      optionQuantities {{
        quantity
        itemOptionSnapshot {{ id name }}
      }}
      value {{ total {{ amount currency formatted }} }}
      balance {{ total {{ amount currency formatted }} }}
      order {{
        displayId
        id
        channelSnapshot {{ id name agent {{ name }} }}
      }}
      {_PRIMARY_GUEST_PII_FIELDS if full_customer_access else ""}
    }}
  """


def build_standalone_addon_sales_query(full_customer_access: bool) -> str:
    """Builds the paginated ``SoldItem`` sales query (PII gated by ``full_customer_access``)."""
    return build_sales_query(_build_sold_item_fields(full_customer_access))


def build_standalone_addon_sales_variables(
    *, start_date_time: str, end_date_time: str, after: str | None, page_size: int
) -> dict[str, Any]:
    """Builds the sales variables for a ``SoldItem`` time-range read.

    The filter is a **top-level** ``SalesFilter`` carrying ``types`` +
    ``purchasedAtRangeUtc``. Two traps make this deliberately spare:

    - **Never set** ``bookingFilter`` (e.g. ``activityIds``, ``timeslotRefid``,
      ``overlapsRange``): its fields become global ``must`` terms on booking-only
      ES fields that ``SoldItem`` docs do not index, silently dropping every item.
    - **Never set** ``primaryGuestEmail``: the resolver force-restricts those
      results to booking/top-level-item types, dropping other item/charge types.
    """
    return {
        "first": page_size,
        "after": after,
        "filter": {
            "types": list(SOLD_ITEM_TYPES),
            "purchasedAtRangeUtc": f"[{start_date_time},{end_date_time}]",
        },
    }


# ---- Raw response shapes -------------------------------------------------


class SoldItemSnapshotNode(TypedDict, total=False):
    id: str
    legacyId: str | None
    name: str


class SoldItemOptionSnapshotNode(TypedDict, total=False):
    id: str
    name: str


class SoldItemOptionQuantityNode(TypedDict, total=False):
    quantity: int
    itemOptionSnapshot: SoldItemOptionSnapshotNode | None


class SoldItemMoneyNode(TypedDict, total=False):
    total: dict[str, Any]


class SoldItemChannelSnapshotNode(TypedDict, total=False):
    id: str
    name: str
    agent: dict[str, Any] | None


class SoldItemOrderNode(TypedDict, total=False):
    displayId: str
    id: str
    channelSnapshot: SoldItemChannelSnapshotNode | None


class SoldItemPrimaryGuestNode(TypedDict, total=False):
    name: str | None
    email: str | None
    phone: str | None


class SoldItemNode(TypedDict, total=False):
    """A single ``SoldItem`` sale node."""

    displayId: str
    id: str
    legacyId: str | None
    forBookingId: str | None
    reservationStatus: str
    purchasedAt: str
    purchasedAtUtc: str
    itemSnapshot: SoldItemSnapshotNode | None
    optionQuantities: list[SoldItemOptionQuantityNode] | None
    value: SoldItemMoneyNode | None
    balance: SoldItemMoneyNode | None
    order: SoldItemOrderNode | None
    primaryGuest: SoldItemPrimaryGuestNode | None


class SoldItemEdge(TypedDict, total=False):
    node: SoldItemNode


class SoldItemSales(TypedDict, total=False):
    pageInfo: dict[str, Any]
    edges: list[SoldItemEdge] | None


class StandaloneAddOnSalesResponse(TypedDict, total=False):
    """The ``data`` payload of the ``SoldItem`` sales query."""

    sales: SoldItemSales | None
