import json
import hashlib
from pathlib import Path

import frappe
from frappe.utils import now_datetime


def make_name(prefix, *parts):
    raw = "|".join(str(part or "") for part in parts)
    digest = hashlib.sha1(raw.encode("utf-8")).hexdigest()[:20]
    return f"{prefix}-{digest}"


def insert_batches(doctype, fields, rows, batch_size=1000):
    total = 0

    for start in range(0, len(rows), batch_size):
        batch = rows[start:start + batch_size]

        frappe.db.bulk_insert(
            doctype,
            fields,
            batch,
            ignore_duplicates=True,
            chunk_size=batch_size,
        )

        total += len(batch)

        if total % 10000 == 0:
            frappe.db.commit()
            print(f"{doctype}: processed {total:,} records")

    frappe.db.commit()
    print(f"{doctype}: finished processing {total:,} records")


def import_locations():
    file_path = Path("/tmp/courier_locations.json")

    if not file_path.exists():
        frappe.throw("Location JSON file not found at /tmp/courier_locations.json")

    print("Reading location dataset...")
    data = json.loads(file_path.read_text(encoding="utf-8"))

    now = now_datetime()
    owner = "Administrator"

    common_fields = [
        "owner", "creation", "modified", "modified_by",
        "docstatus", "idx"
    ]
    common_values = [owner, now, now, owner, 0, 0]

    # 1. Countries
    country_fields = common_fields + [
        "name", "country_name", "country_code",
        "iso3_code", "phone_code", "currency", "active"
    ]

    country_rows = [
        tuple(common_values + [
            c["country_code"],
            c["country_name"],
            c["country_code"],
            c["iso3_code"],
            c["phone_code"],
            c["currency"],
            1,
        ])
        for c in data["countries"]
    ]

    print("Importing countries...")
    insert_batches("Courier Country", country_fields, country_rows)

    # 2. States
    state_name_map = {}
    state_fields = common_fields + [
        "name", "state_name", "state_code", "country", "active"
    ]

    state_rows = []

    for s in data["states"]:
        state_name = make_name(
            "STATE", s["country_code"], s["state_code"], s["state_name"]
        )

        state_name_map[(s["country_code"], s["state_code"])] = state_name

        state_rows.append(tuple(common_values + [
            state_name,
            s["state_name"],
            s["state_code"],
            s["country_code"],
            1,
        ]))

    print("Importing states...")
    insert_batches("State", state_fields, state_rows)

    # 3. Cities
    city_fields = common_fields + [
        "name", "city_name", "state", "country",
        "latitude", "longitude", "shipping_zone", "active"
    ]

    city_rows = []

    for c in data["cities"]:
        state_name = state_name_map.get(
            (c["country_code"], c["state_code"])
        )

        if not state_name:
            continue

        city_name = make_name(
            "CITY",
            c["country_code"],
            c["state_code"],
            c["city_name"],
        )

        latitude = float(c["latitude"]) if c["latitude"] else None
        longitude = float(c["longitude"]) if c["longitude"] else None

        city_rows.append(tuple(common_values + [
            city_name,
            c["city_name"],
            state_name,
            c["country_code"],
            latitude,
            longitude,
            None,
            1,
        ]))

    print("Importing cities...")
    insert_batches("City", city_fields, city_rows)

    print("\n========== IMPORT SUMMARY ==========")
    for doctype in ("Courier Country", "State", "City"):
        print(f"{doctype}: {frappe.db.count(doctype):,} records")

    print("Location import completed.")
