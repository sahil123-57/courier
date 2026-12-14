"""Pure price helpers, with no database, so they are easy to test."""

import math

LANES = ("Local", "Regional", "National", "International")


def lane_type(origin_country, origin_state, origin_city, destination_country, destination_state, destination_city):
    if (origin_country or "") != (destination_country or ""):
        return "International"
    same_state = bool(origin_state) and origin_state == destination_state
    if same_state and (origin_city or "").strip().lower() == (destination_city or "").strip().lower():
        return "Local"
    if same_state:
        return "Regional"
    return "National"


def haversine_km(a, b):
    if not a or not b:
        return 0
    lat1, lon1, lat2, lon2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return round(6371 * 2 * math.asin(math.sqrt(h)), 1)


def calc_amount(base_price, per_kg, weight, per_km=0, distance=0, minimum=0):
    amount = float(base_price or 0) + float(per_kg or 0) * float(weight) + float(per_km or 0) * float(distance or 0)
    return round(max(amount, float(minimum or 0)), 2)


def nearest_hub(point, hubs):
    """hubs is a list of (name, (lat, lng) or None). Returns the closest name, or None."""
    if not point:
        return None
    best, best_km = None, None
    for name, hub_point in hubs:
        if not hub_point:
            continue
        km = haversine_km(point, hub_point)
        if best_km is None or km < best_km:
            best, best_km = name, km
    return best
