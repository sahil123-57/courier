"""Shipping price calculation.

The price comes from the first of these that matches:
1. A Shipping Rate for the exact city pair (an override, kept for older data).
2. A Shipping Rate Card between the Shipping Zones of the two cities.
3. A Shipping Rate Card for the lane type: Local, Regional, National or
   International. The type comes from the country and state of both ends, so any
   country or state an admin adds is priced with no extra setup.

Price = max(minimum charge, base + per kg * weight + per km * distance).
"""

import frappe

from courier.calc import calc_amount, haversine_km, lane_type, nearest_hub

def _city(city, country):
    if not city or not country:
        return None
    return frappe.db.get_value(
        "City",
        {"city_name": city, "country": country},
        ["shipping_zone", "latitude", "longitude"],
        as_dict=True,
    )


def _coords(city_row):
    if city_row and city_row.latitude and city_row.longitude:
        return (float(city_row.latitude), float(city_row.longitude))
    return None


def _card(origin_zone, destination_zone, service_level):
    return frappe.db.get_value(
        "Shipping Rate Card",
        {
            "origin_zone": origin_zone,
            
            "destination_zone": destination_zone,
            "service_level": service_level,
            "active": 1,
        },
        ["base_price", "price_per_kg", "price_per_km", "minimum_charge"],
        as_dict=True,
    )


def _lane_zone(lane):
    return frappe.db.get_value("Shipping Zone", {"zone_type": lane, "active": 1})


def _find_card(origin_zone, destination_zone, service_level):
    """The card for this service, or the Standard card scaled by the service multiplier."""
    card = _card(origin_zone, destination_zone, service_level)
    if card:
        return card, 1
    standard = _card(origin_zone, destination_zone, "Standard")
    multiplier = frappe.db.get_value("Service Level", service_level, "price_multiplier") or 1
    return (standard, multiplier) if standard else (None, 1)


def quote(origin_city, destination_city, service_level, weight, origin_country=None, origin_state=None,
          destination_country=None, destination_state=None):
    weight = float(weight)
    if weight <= 0:
        frappe.throw("Weight must be greater than 0")

    o_city = _city(origin_city, origin_country)
    d_city = _city(destination_city, destination_country)
    distance = haversine_km(_coords(o_city), _coords(d_city))
    lane = lane_type(origin_country, origin_state, origin_city, destination_country, destination_state, destination_city)

    # 1. exact city pair
    rate = frappe.db.get_value(
        "Shipping Rate",
        {"origin_city": origin_city, "destination_city": destination_city, "service_level": service_level},
        ["base_price", "price_per_kg"],
        as_dict=True,
    )
    if rate:
        return {"amount": calc_amount(rate.base_price, rate.price_per_kg, weight), "lane": lane,
                "distance_km": distance, "source": "city rate"}

    # 2. zones set on the cities, 3. zones for the lane type
    pairs = []
    if o_city and d_city and o_city.shipping_zone and d_city.shipping_zone:
        pairs.append((o_city.shipping_zone, d_city.shipping_zone, "zone card"))
    lane_zone = _lane_zone(lane)
    if lane_zone:
        pairs.append((lane_zone, lane_zone, f"{lane.lower()} card"))

    for origin_zone, destination_zone, source in pairs:
        if frappe.db.exists("Serviceability", {"origin_zone": origin_zone, "destination_zone": destination_zone,
                                                "service_level": service_level, "active": 0}):
            frappe.throw(f"{service_level} is not available between these locations")
        card, multiplier = _find_card(origin_zone, destination_zone, service_level)
        if card:
            amount = calc_amount(card.base_price, card.price_per_kg, weight, card.price_per_km, distance,
                                 card.minimum_charge)
            return {"amount": round(amount * multiplier, 2), "lane": lane, "distance_km": distance, "source": source}

    frappe.throw(f"No {service_level} rate is set up for {lane.lower()} shipments yet. Please contact support.")


def get_amount(origin_city, destination_city, service_level, weight, **kwargs):
    return quote(origin_city, destination_city, service_level, weight, **kwargs)["amount"]


def hub_for_city(city, state=None, country=None):
    """The hub that handles a city. Any place can be booked, so this never fails
    while at least one active hub exists.

    Order: a hub in the city, a hub in the same state, the nearest hub by
    distance, a hub in the same country, then any active hub.
    """
    hub = frappe.db.get_value("Hub", {"city": city, "active": 1})
    if hub:
        return hub

    hubs = frappe.get_all("Hub", filters={"active": 1}, fields=["name", "city"], order_by="name asc")
    if not hubs:
        frappe.throw("No delivery hub has been set up yet. Please contact support.")

    here = _coords(_city(city, country))
    state_doc = frappe.db.get_value("State", {"country": country, "state_code": state}) if (country and state) else None

    places = []
    for row in hubs:
        info = frappe.db.get_value("City", {"city_name": row.city}, ["state", "country", "latitude", "longitude"], as_dict=True)
        places.append({
            "name": row.name,
            "state": info.state if info else None,
            "country": info.country if info else None,
            "point": _coords(info),
        })

    if state_doc:
        for p in places:
            if p["state"] == state_doc:
                return p["name"]

    near = nearest_hub(here, [(p["name"], p["point"]) for p in places])
    if near:
        return near

    if country:
        for p in places:
            if p["country"] == country:
                return p["name"]

    return places[0]["name"]
