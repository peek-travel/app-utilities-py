"""The clean data model for a Peek standalone retail/POS sale or booking add-on —
the ``SoldItem`` sale type (display id ``SI-…``), as opposed to a
:class:`~peek_app_utilities.models.peek.booking.Booking`.

It mirrors :class:`Booking` where the concepts align — ``activity_snapshot`` →
:attr:`StandaloneAddOnSale.item_snapshot`, ``ticket_quantities`` →
:attr:`StandaloneAddOnSale.option_quantities` — and adds
:attr:`StandaloneAddOnSale.for_booking_id`, the one field with no booking analog:
``None`` for a standalone retail/POS sale, set to the parent ``B-…`` when the
item is an add-on on a booking. Items are not schedulable, so the booking
start/end/availability fields are intentionally absent.
"""

from __future__ import annotations

from dataclasses import dataclass

from peek_app_utilities.models.peek.money import Money


@dataclass(frozen=True, slots=True, kw_only=True)
class SoldItemSnapshot:
    """The purchased item's product snapshot (mirrors ``Booking.activity_snapshot``)."""

    id: str
    """Gateway UUID of the item product."""
    legacy_id: str | None
    """Alternative identifier for the item product, or ``None``."""
    name: str
    """Item product name."""


@dataclass(frozen=True, slots=True, kw_only=True)
class SoldItemOptionSnapshot:
    """A sold item option's snapshot."""

    id: str
    name: str


@dataclass(frozen=True, slots=True, kw_only=True)
class SoldItemOptionQuantity:
    """A single option and how many of it were sold (mirrors a
    ``Booking.ticket_quantities`` entry)."""

    quantity: int
    """How many of this option were sold."""
    item_option_snapshot: SoldItemOptionSnapshot | None
    """The option's snapshot, or ``None``."""


@dataclass(frozen=True, slots=True, kw_only=True)
class SoldItemValue:
    """A money figure on a sale (its ``total``), used for both value and balance."""

    total: Money
    """The monetary total."""


@dataclass(frozen=True, slots=True, kw_only=True)
class SoldItemOrderAgent:
    """The channel snapshot's agent, when one is set."""

    name: str


@dataclass(frozen=True, slots=True, kw_only=True)
class SoldItemChannelSnapshot:
    """The reseller channel snapshot on a sale's order."""

    id: str
    name: str
    agent: SoldItemOrderAgent | None


@dataclass(frozen=True, slots=True, kw_only=True)
class SoldItemOrder:
    """The order wrapper carrying the channel/reseller snapshot (mirrors
    ``Booking.order``)."""

    display_id: str
    """Human-facing order display id."""
    id: str
    """Order gateway UUID."""
    channel_snapshot: SoldItemChannelSnapshot | None
    """The reseller channel snapshot, or ``None`` for a direct sale."""


@dataclass(frozen=True, slots=True, kw_only=True)
class StandaloneAddOnSale:
    """A standalone retail/POS sale or a booking add-on (a Peek ``SoldItem``,
    display id ``SI-…``). See the module doc for how it maps to :class:`Booking`."""

    display_id: str
    """``SI-…`` display id."""
    id: str
    """Gateway UUID."""
    legacy_id: str | None
    """Alternative identifier for the sale, or ``None``."""

    item_snapshot: SoldItemSnapshot | None
    """The purchased item (mirrors ``Booking.activity_snapshot``)."""

    option_quantities: list[SoldItemOptionQuantity]
    """Per-option quantities (mirrors ``Booking.ticket_quantities``)."""

    for_booking_id: str | None
    """Parent booking id (``B-…``) when this item is an add-on; ``None`` for a
    standalone retail/POS sale. The only field with no booking analog."""

    reservation_status: str
    """Reservation lifecycle status."""

    purchased_at: str
    """Purchase time in the account's local zone (ISO datetime). A ``SoldItem``
    carries no separate UTC purchase time, so convert this client-side if you
    need UTC."""

    value: SoldItemValue | None
    """Total value — the reconciliation figure (mirrors ``Booking.value.total``)."""
    balance: SoldItemValue | None
    """Outstanding balance (mirrors ``Booking.balance.total``)."""

    order: SoldItemOrder | None
    """Order wrapper, carrying the channel/reseller snapshot (mirrors ``Booking.order``)."""

    reseller_id: str | None
    """Reseller id derived from ``order.channel_snapshot.id`` (mirrors
    ``Booking.reseller_id``)."""

    primary_guest_name: str
    """Primary guest name — PII; ``""`` unless ``full_customer_access`` is set."""
    primary_guest_email: str | None
    """Primary guest email — PII; ``None`` unless ``full_customer_access`` is set."""
    primary_guest_phone: str | None
    """Primary guest phone — PII; ``None`` unless ``full_customer_access`` is set."""
