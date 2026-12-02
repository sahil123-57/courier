import frappe

from courier import payment, pricing, scan


def login_required():
    if frappe.session.user == "Guest":
        frappe.throw("Please login", frappe.PermissionError)


def my_booking(name):
    booking = frappe.get_doc("Booking", name)
    if booking.owner != frappe.session.user:
        frappe.throw("Not your booking", frappe.PermissionError)
    return booking


@frappe.whitelist()
def get_quote(origin_city, destination_city, service_level, weight_kg):
    login_required()
    return pricing.get_amount(origin_city, destination_city, service_level, float(weight_kg))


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
                "origin_city": data.get("origin_city"),
                "recipient_name": data.get("recipient_name"),
                "recipient_phone": data.get("recipient_phone"),
                "recipient_address": data.get("recipient_address"),
                "destination_city": data.get("destination_city"),
                "weight_kg": weight,
                "service_level": data.get("service_level"),
                "amount": pricing.get_amount(
                    data.get("origin_city"), data.get("destination_city"), data.get("service_level"), weight
                ),
                "origin_hub": pricing.hub_for_city(data.get("origin_city")),
                "destination_hub": pricing.hub_for_city(data.get("destination_city")),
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
def scan_booking(token, scan_type, proof=None):
    if "Delivery Agent" not in frappe.get_roles():
        frappe.throw("Only delivery agents can scan", frappe.PermissionError)

    agent = frappe.db.get_value(
        "Delivery Agent", {"user": frappe.session.user, "active": 1}, ["hub"], as_dict=True
    )
    if not agent:
        frappe.throw("You are not set up as an active delivery agent")
    agent_hub = agent.hub
    return scan.process_scan(token, scan_type, hub=agent_hub, proof=proof)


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
