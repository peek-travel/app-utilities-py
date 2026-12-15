"""Tests for the SoldItem (standalone/add-on sale) converter."""

from __future__ import annotations

from typing import Any

from peek_app_utilities.internal.peek.standalone_addon_sales.standalone_addon_sale_converter import (
    from_sold_item_node,
    from_standalone_addon_sales_response,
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
)


def full_node() -> dict[str, Any]:
    return {
        "displayId": "SI-1",
        "id": "si_1",
        "legacyId": "legacy-1",
        "forBookingId": None,
        "reservationStatus": "CONFIRMED",
        "purchasedAt": "2026-01-02T10:00:00",
        "purchasedAtUtc": "2026-01-02T18:00:00",
        "itemSnapshot": {"id": "item_1", "legacyId": "l-item", "name": "T-Shirt"},
        "optionQuantities": [
            {"quantity": 2, "itemOptionSnapshot": {"id": "opt_1", "name": "Large"}},
        ],
        "value": {"total": {"amount": "20.00", "currency": "USD", "formatted": "$20.00"}},
        "balance": {"total": {"amount": "0.00", "currency": "USD", "formatted": "$0.00"}},
        "order": {
            "displayId": "O-1",
            "id": "o_1",
            "channelSnapshot": {"id": "chn_1", "name": "Acme", "agent": {"name": "Agent A"}},
        },
        "primaryGuest": {"name": "Ada", "email": "ada@x.com", "phone": "+1"},
    }


def test_maps_a_full_sold_item_node():
    sale = from_sold_item_node(full_node())

    assert sale.display_id == "SI-1"
    assert sale.id == "si_1"
    assert sale.legacy_id == "legacy-1"
    assert sale.for_booking_id is None
    assert sale.item_snapshot == SoldItemSnapshot(id="item_1", legacy_id="l-item", name="T-Shirt")
    assert sale.option_quantities == [
        SoldItemOptionQuantity(
            quantity=2, item_option_snapshot=SoldItemOptionSnapshot(id="opt_1", name="Large")
        )
    ]
    assert sale.value == SoldItemValue(
        total=Money(amount="20.00", currency="USD", formatted="$20.00")
    )
    assert sale.balance == SoldItemValue(
        total=Money(amount="0.00", currency="USD", formatted="$0.00")
    )
    assert sale.order == SoldItemOrder(
        display_id="O-1",
        id="o_1",
        channel_snapshot=SoldItemChannelSnapshot(
            id="chn_1", name="Acme", agent=SoldItemOrderAgent(name="Agent A")
        ),
    )
    assert sale.reseller_id == "chn_1"
    assert sale.primary_guest_name == "Ada"
    assert sale.primary_guest_email == "ada@x.com"
    assert sale.primary_guest_phone == "+1"


def test_maps_an_addon_sale_and_tolerates_missing_pii_and_order():
    node = {
        "displayId": "SI-2",
        "id": "si_2",
        "forBookingId": "B-99",
        "reservationStatus": "CONFIRMED",
        "purchasedAt": "2026-01-02T10:00:00",
        "purchasedAtUtc": "2026-01-02T18:00:00",
    }
    sale = from_sold_item_node(node)

    assert sale.for_booking_id == "B-99"
    assert sale.legacy_id is None
    assert sale.item_snapshot is None
    assert sale.option_quantities == []
    assert sale.value is None
    assert sale.balance is None
    assert sale.order is None
    assert sale.reseller_id is None
    # PII absent (query ran without full_customer_access).
    assert sale.primary_guest_name == ""
    assert sale.primary_guest_email is None
    assert sale.primary_guest_phone is None


def test_tolerates_a_missing_option_snapshot_and_an_empty_total():
    node = {
        "displayId": "SI-4",
        "id": "si_4",
        "reservationStatus": "CONFIRMED",
        "purchasedAt": "2026-01-02T10:00:00",
        "purchasedAtUtc": "2026-01-02T18:00:00",
        "optionQuantities": [{"quantity": 1, "itemOptionSnapshot": None}],
        "value": {"total": None},
    }
    sale = from_sold_item_node(node)
    assert sale.option_quantities == [SoldItemOptionQuantity(quantity=1, item_option_snapshot=None)]
    assert sale.value is None


def test_order_without_channel_snapshot_has_none_reseller():
    node = {**full_node(), "order": {"displayId": "O-3", "id": "o_3", "channelSnapshot": None}}
    sale = from_sold_item_node(node)
    assert sale.order is not None
    assert sale.order.channel_snapshot is None
    assert sale.reseller_id is None


def test_response_maps_all_edges_and_tolerates_missing_data():
    response = {"sales": {"edges": [{"node": full_node()}]}}
    assert [s.display_id for s in from_standalone_addon_sales_response(response)] == ["SI-1"]
    assert from_standalone_addon_sales_response(None) == []
    assert from_standalone_addon_sales_response({}) == []
