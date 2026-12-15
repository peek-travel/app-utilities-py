"""Pure functions mapping raw ``SoldItem`` sale nodes into the clean
:class:`StandaloneAddOnSale` model. No I/O — unit-testable without a client.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from peek_app_utilities.internal.peek.standalone_addon_sales.standalone_addon_sale_queries import (
    SoldItemEdge,
    SoldItemNode,
    StandaloneAddOnSalesResponse,
)
from peek_app_utilities.models.peek.money import Money
from peek_app_utilities.models.peek.standalone_addon_sale import (
    SoldItemChannelSnapshot,
    SoldItemOptionQuantity,
    SoldItemOptionSnapshot,
    SoldItemOrder,
    SoldItemOrderAgent,
    SoldItemSnapshot,
    SoldItemValue,
    StandaloneAddOnSale,
)


def from_standalone_addon_sales_response(
    response: StandaloneAddOnSalesResponse | None,
) -> list[StandaloneAddOnSale]:
    """Converts a ``SoldItem`` sales response into :class:`StandaloneAddOnSale`\\ s."""
    sales = (response or {}).get("sales") or {}
    edges: list[SoldItemEdge] = sales.get("edges") or []
    return [from_sold_item_node(edge.get("node") or {}) for edge in edges]


def _to_money(raw: Any) -> Money | None:
    if not raw:
        return None
    node: Mapping[str, Any] = raw
    return Money(
        amount=node.get("amount") or "",
        currency=node.get("currency") or "",
        formatted=node.get("formatted") or "",
    )


def _to_value(raw: Any) -> SoldItemValue | None:
    if not raw:
        return None
    total = _to_money((raw or {}).get("total"))
    return SoldItemValue(total=total) if total is not None else None


def _to_item_snapshot(raw: Any) -> SoldItemSnapshot | None:
    if not raw:
        return None
    return SoldItemSnapshot(
        id=raw.get("id") or "", legacy_id=raw.get("legacyId"), name=raw.get("name") or ""
    )


def _to_option_snapshot(raw: Any) -> SoldItemOptionSnapshot | None:
    if not raw:
        return None
    return SoldItemOptionSnapshot(id=raw.get("id") or "", name=raw.get("name") or "")


def _to_order(raw: Any) -> SoldItemOrder | None:
    if not raw:
        return None
    channel_snapshot = raw.get("channelSnapshot")
    snapshot = None
    if channel_snapshot:
        agent = channel_snapshot.get("agent")
        snapshot = SoldItemChannelSnapshot(
            id=channel_snapshot.get("id") or "",
            name=channel_snapshot.get("name") or "",
            agent=SoldItemOrderAgent(name=agent.get("name") or "") if agent else None,
        )
    return SoldItemOrder(
        display_id=raw.get("displayId") or "",
        id=raw.get("id") or "",
        channel_snapshot=snapshot,
    )


def from_sold_item_node(node: SoldItemNode) -> StandaloneAddOnSale:
    """Maps one ``SoldItem`` node to a :class:`StandaloneAddOnSale`."""
    option_quantities = [
        SoldItemOptionQuantity(
            quantity=oq.get("quantity") or 0,
            item_option_snapshot=_to_option_snapshot(oq.get("itemOptionSnapshot")),
        )
        for oq in node.get("optionQuantities") or []
    ]
    order = _to_order(node.get("order"))
    primary_guest = node.get("primaryGuest") or {}
    return StandaloneAddOnSale(
        display_id=node.get("displayId") or "",
        id=node.get("id") or "",
        legacy_id=node.get("legacyId"),
        item_snapshot=_to_item_snapshot(node.get("itemSnapshot")),
        option_quantities=option_quantities,
        for_booking_id=node.get("forBookingId"),
        reservation_status=node.get("reservationStatus") or "",
        purchased_at=node.get("purchasedAt") or "",
        purchased_at_utc=node.get("purchasedAtUtc") or "",
        value=_to_value(node.get("value")),
        balance=_to_value(node.get("balance")),
        order=order,
        # Mirrors the booking converter: the reseller id is the channel snapshot id.
        reseller_id=order.channel_snapshot.id if order and order.channel_snapshot else None,
        # PII — absent (→ ""/None) unless the query ran under full_customer_access.
        primary_guest_name=primary_guest.get("name") or "",
        primary_guest_email=primary_guest.get("email"),
        primary_guest_phone=primary_guest.get("phone"),
    )
