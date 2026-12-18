"""Clean, public data models for a booking's add-ons.

:class:`BookingAddon` is the clean, grouped view returned by
``BookingService.list_addons``. :class:`AddonItem` is the detailed, pre-grouping
view (refids + reservation statuses, every option kept) returned by
``BookingService.get_addon_items``.
"""

from __future__ import annotations

from dataclasses import dataclass

from peek_app_utilities.models.peek.money import Money


@dataclass(frozen=True, slots=True, kw_only=True)
class AddonItemOption:
    """One add-on option on a booking, with the refids and reservation statuses
    needed to identify and mutate it.

    This is the detailed, pre-grouping view returned by
    ``BookingService.get_addon_items``. :class:`BookingAddonOption` is the clean,
    grouped view returned by ``BookingService.list_addons``.
    """

    item_id: str
    """The add-on item id (``itemSnapshot.id``)."""
    option_id: str
    """The add-on item option id (``itemOptionSnapshot.id``)."""
    item_name: str
    """The add-on item name (``itemSnapshot.name``)."""
    option_name: str
    """The add-on item option name (``itemOptionSnapshot.name``)."""
    option_refid: str
    """The item option refid, used to build add/cancel mutations."""
    option_reservation_status: str
    """The item option reservation status (e.g. ``"CONFIRMED"``, ``"CANCELED"``)."""
    item_reservation_status: str
    """The parent item reservation status (e.g. ``"CONFIRMED"``, ``"CANCELED"``)."""
    item_refid: str
    """The parent item refid, used to build add/cancel mutations."""


@dataclass(frozen=True, slots=True, kw_only=True)
class AddonItem:
    """One add-on item on a booking, with per-item and per-option refids and
    reservation statuses.

    This is the detailed, pre-grouping view returned by
    ``BookingService.get_addon_items``. It keeps every option (including canceled
    ones) and does not combine options by option id. For the clean, grouped view,
    use :class:`BookingAddon` (``BookingService.list_addons``).
    """

    booking_id: str
    """The booking id this item belongs to."""
    display_id: str
    """The booking's human-facing display id."""
    order_id: str
    """The order id the item lives on."""
    total: Money | None
    """The booking line-item total for this add-on item, when present."""
    booking_quote_refid: str
    """The booking quote refid, used to build add/cancel mutations."""
    booking_quote_reservation_status: str
    """The booking quote reservation status (e.g. ``"CONFIRMED"``, ``"CANCELED"``)."""
    addon_item_options: list[AddonItemOption]
    """The options on this add-on item, one entry per unit (never grouped)."""


@dataclass(frozen=True, slots=True, kw_only=True)
class BookingAddonOption:
    """A single add-on option with the quantity attached to the booking."""

    addon_option_id: str
    """The item option id (``itemOptionSnapshot.id``)."""
    addon_option_name: str
    """The item option name (``itemOptionSnapshot.name``)."""
    quantity: int
    """How many live (non-canceled) units of this option are on the booking."""


@dataclass(frozen=True, slots=True, kw_only=True)
class BookingAddon:
    """An add-on attached to a booking, grouped by add-on item."""

    addon_id: str
    """The add-on item id (``itemSnapshot.id``)."""
    addon_name: str
    """The add-on item name (``itemSnapshot.name``)."""
    total: Money | None
    """The booking line-item total for this add-on, when present."""
    addon_options: list[BookingAddonOption]
    """Live options on this add-on, combined by option id with a count."""


@dataclass(frozen=True, slots=True, kw_only=True)
class BookingAddons:
    """A booking's add-ons."""

    booking_id: str
    """The booking id these add-ons belong to."""
    display_id: str
    """The booking's human-facing display id."""
    order_id: str
    """The order id the add-ons live on."""
    addons: list[BookingAddon]
    """Add-ons with at least one live option; fully-canceled add-ons are omitted."""


@dataclass(frozen=True, slots=True, kw_only=True)
class BookingAddonsMutationResult:
    """Result of an add-on mutation (add or remove). Both operations finish by
    re-listing the booking's add-ons and returning the post-change state rather
    than echoing quote details."""

    updated_booking_addons: BookingAddons
