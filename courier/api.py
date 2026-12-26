import frappe

from courier.calc import order_stops
from datetime import datetime

from courier import payment, pricing, scan


def login_required():
    if frappe.session.user == "Guest":
        frappe.throw("Please login", frappe.PermissionError)


def my_booking(name):
    booking = frappe.get_doc("Booking", name)
    if booking.owner != frappe.session.user:
        frappe.throw("Not your booking", frappe.PermissionError)
    return booking


def role_flags():
    roles = frappe.get_roles()
    manager = "Courier Manager" in roles or "System Manager" in roles
    return {"is_agent": "Delivery Agent" in roles, "is_manager": manager}


@frappe.whitelist()
def get_account():
    login_required()
    row = frappe.db.get_value("User", frappe.session.user, ["full_name", "user_image"], as_dict=True) or {}
    return {
        "user": frappe.session.user,
        "full_name": row.get("full_name") or frappe.session.user,
        "image": row.get("user_image") or "",
        **role_flags(),
    }


@frappe.whitelist()
def get_countries():
    login_required()
    if frappe.db.count("Courier Country") == 0:
        from courier import setup

        setup.seed_locations()
    return frappe.get_all("Courier Country", filters={"active": 1}, fields=["country_code as code", "country_name as name"],
                          order_by="country_name asc", limit_page_length=0)


@frappe.whitelist()
def get_states(country):
    login_required()
    return frappe.get_all("State", filters={"country": country, "active": 1},
                          fields=["state_code as code", "state_name as name"], order_by="state_name asc",
                          limit_page_length=0)


@frappe.whitelist()
def get_cities(country, state=None):
    login_required()
    filters = {"country": country, "active": 1}
    if state:
        state_doc = frappe.db.get_value("State", {"country": country, "state_code": state})
        if not state_doc:
            return []
        filters["state"] = state_doc
    return frappe.get_all("City", filters=filters,
                          fields=["city_name as name", "latitude as lat", "longitude as lng"],
                          order_by="city_name asc", limit_page_length=2000)


@frappe.whitelist()
def get_quote(origin_city, destination_city, service_level, weight_kg, origin_country=None, origin_state=None,
              destination_country=None, destination_state=None):
    login_required()
    return pricing.quote(origin_city, destination_city, service_level, float(weight_kg),
                         origin_country=origin_country, origin_state=origin_state,
                         destination_country=destination_country, destination_state=destination_state)


@frappe.whitelist()
def create_booking(data):
    login_required()
    data = frappe.parse_json(data)

    key = f"{frappe.session.user}:{data.get('booking_key')}"
    name = frappe.db.get_value("Booking", {"booking_key": key})

    if name:
        booking = frappe.get_doc("Booking", name)
    else:
        weight = float(data.get("weight_kg"))
        booking = frappe.get_doc(
            {
                "doctype": "Booking",
                "booking_key": key,
                "sender_name": data.get("sender_name"),
                "sender_phone": data.get("sender_phone"),
                "sender_address": data.get("sender_address"),
                "sender_email": data.get("sender_email"),
                "origin_country": data.get("origin_country"),
                "origin_state": data.get("origin_state"),
                "origin_city": data.get("origin_city"),
                "recipient_name": data.get("recipient_name"),
                "recipient_phone": data.get("recipient_phone"),
                "recipient_address": data.get("recipient_address"),
                "recipient_email": data.get("recipient_email"),
                "destination_country": data.get("destination_country"),
                "destination_state": data.get("destination_state"),
                "destination_city": data.get("destination_city"),
                "weight_kg": weight,
                "service_level": data.get("service_level"),
                "amount": pricing.get_amount(
                    data.get("origin_city"), data.get("destination_city"), data.get("service_level"), weight,
                    origin_country=data.get("origin_country"), origin_state=data.get("origin_state"),
                    destination_country=data.get("destination_country"), destination_state=data.get("destination_state"),
                ),
                "origin_hub": pricing.hub_for_city(data.get("origin_city"), data.get("origin_state"), data.get("origin_country")),
                "destination_hub": pricing.hub_for_city(data.get("destination_city"), data.get("destination_state"), data.get("destination_country")),
            }
        ).insert(ignore_permissions=True)

    pay = payment.start_payment(booking)
    return {
        "booking": booking.name,
        "amount": booking.amount,
        "order_id": pay["order_id"],
        "key_id": pay["key_id"],
    }


@frappe.whitelist()
def confirm_payment(booking, order_id, payment_id, signature):
    my_booking(booking)
    payment.confirm_checkout(order_id, payment_id, signature)
    return payment.process_payment(booking, sync=False)


@frappe.whitelist()
def resume_payment(booking):
    b = my_booking(booking)
    if b.payment_status != "Unpaid":
        frappe.throw("This booking is already paid")
    pay = payment.start_payment(b)
    return {"booking": b.name, "amount": b.amount, "order_id": pay["order_id"], "key_id": pay["key_id"]}


@frappe.whitelist()
def sync_payment(booking):
    my_booking(booking)
    return payment.process_payment(booking)


@frappe.whitelist()
def my_bookings():
    login_required()
    return frappe.get_all(
        "Booking",
        filters={"owner": frappe.session.user},
        fields=["name", "recipient_name", "destination_city", "status", "payment_status", "is_return", "creation"],
        order_by="creation desc",
    )


@frappe.whitelist()
def track_booking(name):
    booking = my_booking(name)
    events = frappe.get_all(
        "Scan Event",
        filters={"booking": name},
        fields=["status", "hub", "creation"],
        order_by="seq asc",
    )
    return {"booking": booking.name, "status": scan.current_status(name), "events": events}


@frappe.whitelist()
def get_label(name):
    booking = my_booking(name)
    if booking.payment_status == "Unpaid":
        frappe.throw("Label is available after payment")
    return {
        "booking": booking.name,
        "token": booking.token,
        "sender": [booking.sender_name, booking.sender_phone, booking.sender_address, booking.origin_city],
        "recipient": [booking.recipient_name, booking.recipient_phone, booking.recipient_address, booking.destination_city],
        "weight_kg": booking.weight_kg,
        "service_level": booking.service_level,
    }


@frappe.whitelist()
def raise_return(name):
    login_required()
    return scan.start_return(name, frappe.session.user)


@frappe.whitelist()
def scan_booking(token, scan_type, proof=None, signature=None):
    if "Delivery Agent" not in frappe.get_roles():
        frappe.throw("Only delivery agents can scan", frappe.PermissionError)

    agent = frappe.db.get_value(
        "Delivery Agent", {"user": frappe.session.user, "active": 1}, ["hub"], as_dict=True
    )
    if not agent:
        frappe.throw("You are not set up as an active delivery agent")
    agent_hub = agent.hub
    return scan.process_scan(token, scan_type, hub=agent_hub, proof=proof, signature=signature)


@frappe.whitelist()
def my_route():
    if "Delivery Agent" not in frappe.get_roles():
        frappe.throw("Only delivery agents can use this", frappe.PermissionError)
    agent = frappe.db.get_value("Delivery Agent", {"user": frappe.session.user, "active": 1}, ["hub"], as_dict=True)
    if not agent:
        frappe.throw("You are not set up as an active delivery agent")

    hub_city = frappe.db.get_value("Hub", agent.hub, "city")
    hub_country = frappe.db.get_value("City", {"city_name": hub_city}, "country")
    start = pricing.city_point(hub_city, hub_country)

    rows = frappe.get_all(
        "Booking",
        filters={"destination_hub": agent.hub, "status": ["in", ["Out for Delivery", "Return Out for Delivery"]]},
        fields=["name", "recipient_name", "recipient_phone", "recipient_address", "destination_city", "destination_country"],
    )
    by_name = {r.name: r for r in rows}
    points = {r.name: pricing.city_point(r.destination_city, r.destination_country) for r in rows}
    ordered = order_stops(start, [(r.name, points[r.name]) for r in rows]) if start else [(r.name, 0) for r in rows]

    stops = []
    for number, (name, km) in enumerate(ordered, start=1):
        r, point = by_name[name], points[name]
        stops.append({
            "order": number, "booking": name, "recipient": r.recipient_name, "phone": r.recipient_phone,
            "address": r.recipient_address, "city": r.destination_city, "km": km,
            "lat": point[0] if point else None, "lng": point[1] if point else None,
        })

    located = [s for s in stops if s["lat"] is not None][:9]
    url = None
    if start and located:
        waypoints = "|".join(f"{s['lat']},{s['lng']}" for s in located[:-1])
        url = (f"https://www.google.com/maps/dir/?api=1&origin={start[0]},{start[1]}"
               f"&destination={located[-1]['lat']},{located[-1]['lng']}" + (f"&waypoints={waypoints}" if waypoints else ""))
    return {"hub": agent.hub, "stops": stops, "total_km": round(sum(s["km"] for s in stops), 1), "maps_url": url}


@frappe.whitelist()
def ops_bookings(in_flight=1):
    if not role_flags()["is_manager"]:
        frappe.throw("Only ops can do this", frappe.PermissionError)
    filters = {}
    if int(in_flight):
        filters["status"] = ["not in", ["Delivered", "Returned", "Unpaid"]]
    rows = frappe.get_all(
        "Booking", filters=filters, order_by="modified desc", limit_page_length=300,
        fields=["name", "owner", "origin_city", "destination_city", "recipient_name", "status", "payment_status", "is_return", "modified"],
    )
    return rows


@frappe.whitelist()
def ops_action(name, action, reason=""):
    roles = frappe.get_roles()
    if "Courier Manager" not in roles and "System Manager" not in roles:
        frappe.throw("Only ops can do this", frappe.PermissionError)
    scan.ops_action(name, action, reason)
    return scan.current_status(name)


@frappe.whitelist()
def dev_simulate_payment(name):
    if not frappe.conf.get("developer_mode"):
        frappe.throw("Only available in developer mode")
    booking = my_booking(name)
    if booking.payment_status == "Paid":
        return "ok"
    order = frappe.get_doc(
        doctype="Razorpay Order",
        order_id="order_sim_" + frappe.generate_hash(length=10),
        amount=booking.amount,
        currency="INR",
        status="Pending",
        ref_dt="Booking",
        ref_dn=booking.name,
        meta_data="{}",
    ).insert(ignore_permissions=True)
    order.status = "Paid"
    order.payment_id = "pay_simulated"
    order.save(ignore_permissions=True)
    return "ok"


@frappe.whitelist()
def get_dashboard_analytics(months=12):
    login_required()

    months = max(3, min(int(months), 24))

    records = frappe.get_all(
        "Booking",
        filters={"owner": frappe.session.user},
        fields=[
            "creation",
            "status",
            "payment_status",
            "service_level",
            "origin_city",
            "destination_city",
            "amount",
            "weight_kg",
            "is_return",
        ],
    )

    now = frappe.utils.now_datetime()
    month_buckets = []

    for offset in range(months - 1, -1, -1):
        month_number = now.month - offset
        year = now.year

        while month_number <= 0:
            month_number += 12
            year -= 1

        month_key = f"{year}-{month_number:02d}"
        month_buckets.append({
            "key": month_key,
            "label": datetime(year, month_number, 1).strftime("%b %Y"),
            "count": 0,
        })

    month_lookup = {item["key"]: item for item in month_buckets}

    statuses = {}
    payments = {}
    services = {}
    routes = {}

    total = 0
    paid_count = 0
    paid_value = 0
    returns = 0
    total_weight = 0

    for record in records:
        total += 1

        creation = frappe.utils.get_datetime(record.creation)
        month_key = creation.strftime("%Y-%m")

        if month_key in month_lookup:
            month_lookup[month_key]["count"] += 1

        status = record.status or "Unknown"
        payment = record.payment_status or "Unknown"
        service = record.service_level or "Unknown"

        statuses[status] = statuses.get(status, 0) + 1
        payments[payment] = payments.get(payment, 0) + 1
        services[service] = services.get(service, 0) + 1

        route = f"{record.origin_city or 'Unknown'} → {record.destination_city or 'Unknown'}"
        routes[route] = routes.get(route, 0) + 1

        if payment == "Paid":
            paid_count += 1
            paid_value += float(record.amount or 0)

        if record.is_return:
            returns += 1

        total_weight += float(record.weight_kg or 0)

    top_routes = [
        {"route": route, "count": count}
        for route, count in sorted(
            routes.items(), key=lambda item: item[1], reverse=True
        )[:5]
    ]

    return {
        "summary": {
            "total_bookings": total,
            "paid_bookings": paid_count,
            "paid_value": round(paid_value, 2),
            "return_shipments": returns,
            "total_weight": round(total_weight, 2),
        },
        "monthly": month_buckets,
        "statuses": [
            {"label": label, "count": count}
            for label, count in sorted(statuses.items())
        ],
        "payments": [
            {"label": label, "count": count}
            for label, count in sorted(payments.items())
        ],
        "services": [
            {"label": label, "count": count}
            for label, count in sorted(services.items())
        ],
        "top_routes": top_routes,
    }
