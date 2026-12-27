import json
from pathlib import Path

import frappe
from frappe.utils import now_datetime

from courier.import_locations import make_name
from courier.scan import get_secret

ROLES = ["Courier Manager", "Delivery Agent", "Courier Customer"]

SERVICES = [
    ("Standard", "Economy delivery", 3, 5, 1.0),
    ("Express", "Priority delivery", 1, 2, 1.5),
]

ZONES = [
    ("Local Zone", "Local", "Same city"),
    ("Regional Zone", "Regional", "Same state or province"),
    ("National Zone", "National", "Same country, different state"),
    ("International Zone", "International", "Different countries"),
]

# zone, base price, price per kg, price per km, minimum charge (Standard; Express is Standard x multiplier)
RATES = [
    ("Local Zone", 30, 8, 0, 40),
    ("Regional Zone", 50, 12, 0.05, 60),
    ("National Zone", 80, 18, 0.03, 100),
    ("International Zone", 900, 450, 0, 900),
]

# city, state code, latitude, longitude
DEMO_CITIES = [
    ("Delhi", "DL", 28.6139, 77.2090),
    ("Mumbai", "MH", 19.0760, 72.8777),
    ("Pune", "MH", 18.5204, 73.8567),
    ("Bengaluru", "KA", 12.9716, 77.5946),
    ("Chennai", "TN", 13.0827, 80.2707),
    ("Kolkata", "WB", 22.5726, 88.3639),
]


def seed():
    create_roles()
    get_secret()
    configure_email()
    seed_pricing()
    seed_locations()
    seed_demo_hubs()
    frappe.db.set_single_value("Website Settings", "disable_signup", 0)


def configure_email():
    user = frappe.conf.get("courier_gmail_user")
    password = frappe.conf.get("courier_gmail_password")
    if not (user and password):
        return

    name = "Courier Gmail"
    account = frappe.get_doc("Email Account", name) if frappe.db.exists("Email Account", name) else frappe.new_doc("Email Account")
    account.update({
        "email_account_name": name,
        "email_id": user,
        "login_id": user,
        "password": password,
        "service": "GMail",
        "smtp_server": "smtp.gmail.com",
        "smtp_port": 587,
        "use_tls": 1,
        "use_ssl_for_outgoing": 0,
        "enable_outgoing": 1,
        "default_outgoing": 1,
        "enable_incoming": 0,
    })
    try:
        account.save(ignore_permissions=True)
        frappe.db.commit()
    except Exception:
        frappe.log_error(title="Courier: could not set up the Gmail account")
        raise


def create_roles():
    for role in ROLES:
        if not frappe.db.exists("Role", role):
            frappe.get_doc({"doctype": "Role", "role_name": role, "desk_access": 0 if role == "Courier Customer" else 1}).insert(
                ignore_permissions=True
            )


def seed_pricing():
    for name, description, low, high, multiplier in SERVICES:
        if not frappe.db.exists("Service Level", name):
            frappe.get_doc({"doctype": "Service Level", "service_name": name, "description": description,
                            "delivery_days_min": low, "delivery_days_max": high, "price_multiplier": multiplier,
                            "active": 1}).insert(ignore_permissions=True)

    for name, zone_type, description in ZONES:
        if not frappe.db.exists("Shipping Zone", name):
            frappe.get_doc({"doctype": "Shipping Zone", "zone_name": name, "zone_type": zone_type,
                            "description": description, "active": 1}).insert(ignore_permissions=True)

    if frappe.db.exists("Shipping Rate Card", {"origin_zone": ["is", "set"]}):
        return
    for zone, base, per_kg, per_km, minimum in RATES:
        for service, _, _, _, multiplier in SERVICES:
            frappe.get_doc({"doctype": "Shipping Rate Card", "origin_zone": zone, "destination_zone": zone,
                            "service_level": service, "currency": "INR",
                            "base_price": round(base * multiplier, 2), "price_per_kg": round(per_kg * multiplier, 2),
                            "price_per_km": round(per_km * multiplier, 4),
                            "minimum_charge": round(minimum * multiplier, 2), "active": 1}).insert(ignore_permissions=True)


def seed_locations():
    data = json.loads((Path(__file__).parent / "data" / "locations.json").read_text(encoding="utf-8"))
    now, owner = now_datetime(), "Administrator"
    common = [owner, now, now, owner, 0, 0]
    common_fields = ["owner", "creation", "modified", "modified_by", "docstatus", "idx"]

    if frappe.db.count("Courier Country") == 0:
        countries = [tuple(common + [code, name, code, "", phone, currency, 1]) for code, name, phone, currency in data["countries"]]
        frappe.db.bulk_insert("Courier Country", common_fields + ["name", "country_name", "country_code", "iso3_code", "phone_code", "currency", "active"],
                              countries, ignore_duplicates=True)

    if frappe.db.count("State") == 0:
        states = [tuple(common + [make_name("STATE", country, code, name), name, code, country, 1]) for country, code, name in data["states"]]
        for start in range(0, len(states), 1000):
            frappe.db.bulk_insert("State", common_fields + ["name", "state_name", "state_code", "country", "active"],
                                  states[start:start + 1000], ignore_duplicates=True)
    frappe.db.commit()


def seed_demo_hubs():
    if frappe.db.count("Hub") > 0:
        return
    for city, state_code, lat, lng in DEMO_CITIES:
        state = frappe.db.get_value("State", {"country": "IN", "state_code": state_code})
        if not frappe.db.exists("City", {"city_name": city, "country": "IN"}):
            frappe.get_doc({"doctype": "City", "city_name": city, "state": state, "country": "IN",
                            "latitude": lat, "longitude": lng, "active": 1}).insert(ignore_permissions=True)
        frappe.get_doc({"doctype": "Hub", "hub_name": f"{city} Hub", "city": city, "country": "IN", "active": 1}).insert(ignore_permissions=True)
