
import math

import frappe


def calc_amount(base_price, per_kg, weight):
    """Calculate the total shipping price."""

    try:
        base_price = float(base_price)
        per_kg = float(per_kg)
        weight = float(weight)

    except (TypeError, ValueError):
        frappe.throw("Invalid pricing or weight information")

    if not all(math.isfinite(value) for value in (
        base_price, per_kg, weight
    )):
        frappe.throw("Pricing and weight must be valid numbers")

    if base_price < 0 or per_kg < 0:
        frappe.throw("Shipping rates cannot be negative")

    if weight <= 0:
        frappe.throw("Parcel weight must be greater than zero")

    return round(base_price + per_kg * weight, 2)


def get_amount(origin_city, destination_city, service_level, weight):
    """Fetch the shipping rate and calculate the final amount."""

    # Validate required inputs.
    if not origin_city:
        frappe.throw("Origin city is required")

    if not destination_city:
        frappe.throw("Destination city is required")

    if not service_level:
        frappe.throw("Service level is required")

    # Find the matching shipping rate.
    rate = frappe.db.get_value(
        "Shipping Rate",
        {
            "origin_city": origin_city,
            "destination_city": destination_city,
            "service_level": service_level,
        },
        ["base_price", "price_per_kg"],
        as_dict=True,
    )

    if not rate:
        frappe.throw(
            f"No rate for {origin_city} to "
            f"{destination_city} ({service_level})"
        )

    # Calculate the final shipping amount.
    return calc_amount(
        rate.base_price,
        rate.price_per_kg,
        weight
    )


def hub_for_city(city):
    """Find an active courier hub for the given city."""

    if not city:
        frappe.throw("City is required")

    hub = frappe.db.get_value(
        "Hub",
        {
            "city": city,
            "active": 1,
        },
        "name",
    )

    if not hub:
        frappe.throw(
            f"We have no active hub in {city}"
        )

    return hub
