
import frappe

from courier import payment, pricing, scan


def login_required():
    """Ensure the current user is logged in."""

    if frappe.session.user == "Guest":
        frappe.throw(
            "Please login",
            frappe.PermissionError
        )


def my_booking(name):
    """Fetch a booking only if it belongs to the current user."""

    login_required()

    booking = frappe.get_doc("Booking", name)

    if booking.owner != frappe.session.user:
        frappe.throw(
            "Not your booking",
            frappe.PermissionError
        )

    return booking


def validate_weight(weight_kg):
    """Validate and convert parcel weight."""

    try:
        weight = float(weight_kg)
    except (TypeError, ValueError):
        frappe.throw("Invalid parcel weight")

    if weight <= 0:
        frappe.throw("Parcel weight must be greater than zero")

    return weight


def validate_booking_data(data):
    """Check mandatory booking information."""

    if not isinstance(data, dict):
        frappe.throw("Invalid booking data")

    required_fields = [
        "booking_key",
        "sender_name",
        "sender_phone",
        "sender_address",
        "origin_city",
        "recipient_name",
        "recipient_phone",
        "recipient_address",
        "destination_city",
        "weight_kg",
        "service_level",
    ]

    for field in required_fields:
        if data.get(field) is None or not str(data.get(field)).strip():
            frappe.throw(f"Missing required field: {field}")


@frappe.whitelist()
def get_quote(origin_city, destination_city, service_level, weight_kg):
    """Calculate the courier booking amount."""

    login_required()

    weight = validate_weight(weight_kg)

    return pricing.get_amount(
        origin_city,
        destination_city,
        service_level,
        weight
    )


@frappe.whitelist()
def create_booking(data):
    """Create a booking and initiate its payment."""

    login_required()

    # Convert incoming JSON into Python data.
    data = frappe.parse_json(data)

    validate_booking_data(data)

    weight = validate_weight(data.get("weight_kg"))

    # Generate a user-specific idempotency key.
    key = (
        f"{frappe.session.user}:"
        f"{data.get('booking_key')}"
    )

    # Check whether this booking was already created.
    name = frappe.db.get_value(
        "Booking",
        {"booking_key": key},
        "name"
    )

    if name:
        booking = frappe.get_doc("Booking", name)

        if booking.owner != frappe.session.user:
            frappe.throw(
                "Not your booking",
                frappe.PermissionError
            )

    else:
        amount = pricing.get_amount(
            data.get("origin_city"),
            data.get("destination_city"),
            data.get("service_level"),
            weight
        )

        origin_hub = pricing.hub_for_city(
            data.get("origin_city")
        )

        destination_hub = pricing.hub_for_city(
            data.get("destination_city")
        )

        if not origin_hub or not destination_hub:
            frappe.throw(
                "Unable to find a hub for the selected cities"
            )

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

                "amount": amount,

                "origin_hub": origin_hub,
                "destination_hub": destination_hub,
            }
        ).insert(ignore_permissions=True)

    # Initiate payment.
    pay = payment.start_payment(booking)

    return {
        "booking": booking.name,
        "amount": booking.amount,
        "order_id": pay["order_id"],
        "key_id": pay["key_id"],
    }


@frappe.whitelist()
def my_bookings():
    """Return all bookings belonging to the logged-in user."""

    login_required()

    return frappe.get_all(
        "Booking",
        filters={
            "owner": frappe.session.user
        },
        fields=[
            "name",
            "recipient_name",
            "destination_city",
            "status",
            "payment_status",
            "is_return",
            "creation",
        ],
        order_by="creation desc",
    )


@frappe.whitelist()
def track_booking(name):
    """Return booking status and complete scan history."""

    booking = my_booking(name)

    events = frappe.get_all(
        "Scan Event",
        filters={
            "booking": name
        },
        fields=[
            "status",
            "hub",
            "creation",
        ],
        order_by="seq asc",
    )

    return {
        "booking": booking.name,
        "status": scan.current_status(name),
        "events": events,
    }


@frappe.whitelist()
def get_label(name):
    """Return barcode token and shipping label information."""

    booking = my_booking(name)

    if booking.payment_status == "Unpaid":
        frappe.throw(
            "Label is available after payment"
        )

    return {
        "booking": booking.name,
        "token": booking.token,

        "sender": [
            booking.sender_name,
            booking.sender_phone,
            booking.sender_address,
            booking.origin_city,
        ],

        "recipient": [
            booking.recipient_name,
            booking.recipient_phone,
            booking.recipient_address,
            booking.destination_city,
        ],

        "weight_kg": booking.weight_kg,
        "service_level": booking.service_level,
    }


@frappe.whitelist()
def raise_return(name):
    """Create a return booking for the current user."""

    login_required()

    return scan.start_return(
        name,
        frappe.session.user
    )


@frappe.whitelist()
def scan_booking(token, scan_type, proof=None):
    """Allow authorized delivery agents to scan bookings."""

    login_required()

    # Verify delivery agent role.
    if "Delivery Agent" not in frappe.get_roles():
        frappe.throw(
            "Only delivery agents can scan",
            frappe.PermissionError
        )

    # Find the active delivery agent.
    agent = frappe.db.get_value(
        "Delivery Agent",
        {
            "user": frappe.session.user,
            "active": 1,
        },
        ["hub"],
        as_dict=True,
    )

    if not agent:
        frappe.throw(
            "You are not set up as an active delivery agent"
        )

    agent_hub = agent.hub

    # Process the barcode scan.
    return scan.process_scan(
        token,
        scan_type,
        hub=agent_hub,
        proof=proof
    )


@frappe.whitelist()
def ops_action(name, action, reason=""):
    """Allow authorized managers to perform operational actions."""

    login_required()

    roles = frappe.get_roles()

    if (
        "Courier Manager" not in roles
        and "System Manager" not in roles
    ):
        frappe.throw(
            "Only ops can do this",
            frappe.PermissionError
        )

    scan.ops_action(
        name,
        action,
        reason
    )

    return scan.current_status(name)


@frappe.whitelist()
def dev_simulate_payment(name):
    """Simulate successful payment in developer mode."""

    login_required()

    if not frappe.conf.get("developer_mode"):
        frappe.throw(
            "Only available in developer mode"
        )

    booking = my_booking(name)

    if booking.payment_status == "Paid":
        return "ok"

    order = frappe.get_doc(
        {
            "doctype": "Razorpay Order",
            "order_id": "order_sim_" + frappe.generate_hash(length=10),
            "amount": booking.amount,
            "currency": "INR",
            "status": "Pending",
            "ref_dt": "Booking",
            "ref_dn": booking.name,
            "meta_data": "{}",
        }
    ).insert(ignore_permissions=True)

    order.status = "Paid"
    order.payment_id = "pay_simulated"

    order.save(ignore_permissions=True)

    return "ok"
