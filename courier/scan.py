
import frappe

from courier import state_machine
from courier.signing import make_token, read_token
from courier.state_machine import ScanError


# Booking statuses where delivery can be marked as failed.
FAILABLE = (
    "Out for Delivery",
    "Return Out for Delivery",
)


# Booking statuses where an operational hold is allowed.
HOLDABLE = (
    "In at Origin Hub",
    "In at Destination Hub",
    "Return In at Pickup Hub",
    "Return In at Drop Hub",
)


def get_secret():
    """Get the courier security secret from site configuration."""

    secret = frappe.conf.get("courier_secret")

    if not secret:
        frappe.throw(
            "courier_secret is not set in site_config.json"
        )

    return secret


def current_status(booking_name):
    """Return the latest status of a booking."""

    last = frappe.get_all(
        "Scan Event",
        filters={"booking": booking_name},
        fields=["status"],
        order_by="seq desc",
        limit=1,
    )

    return last[0].status if last else "Unpaid"


def add_event(
    booking,
    scan_type,
    status,
    hub=None,
    proof=None,
    note=None,
    unique=False,
):
    """Create a new Scan Event and update the booking status."""

    seq = (
        frappe.db.count(
            "Scan Event",
            {"booking": booking.name}
        )
        + 1
    )

    key = f"{booking.name}:{status}"

    if unique:
        key = f"{key}:{seq}"

    frappe.get_doc(
        {
            "doctype": "Scan Event",
            "booking": booking.name,
            "seq": seq,
            "scan_type": scan_type,
            "status": status,
            "hub": hub,
            "scanned_by": frappe.session.user,
            "proof": proof,
            "note": note,
            "scan_key": key,
        }
    ).insert(ignore_permissions=True)

    booking.db_set("status", status)


def process_scan(token, scan_type, hub=None, proof=None):
    """Validate and process a barcode scan."""

    # Decode the barcode token.
    name = read_token(token, get_secret())

    if not name or not frappe.db.exists("Booking", name):
        frappe.throw("Invalid barcode")

    # Lock the booking while processing the scan.
    booking = frappe.get_doc(
        "Booking",
        name,
        for_update=True
    )

    # Verify payment before forward pickup.
    if (
        scan_type == "pickup"
        and not booking.is_return
        and booking.payment_status != "Paid"
    ):
        frappe.throw(
            "Payment is not confirmed for this booking"
        )

    # Determine booking direction.
    direction = "Return" if booking.is_return else "Forward"

    # Get current booking status.
    status = current_status(booking.name)

    try:
        action, new_status = state_machine.decide(
            direction,
            status,
            scan_type,
            hub,
            booking.origin_hub,
            booking.destination_hub,
        )

    except ScanError as e:
        frappe.throw(str(e))

    # Handle duplicate scans.
    if action == "duplicate":
        return {
            "booking": booking.name,
            "status": status,
            "duplicate": True,
        }

    # Save the scan event.
    add_event(
        booking,
        scan_type,
        new_status,
        hub=hub,
        proof=proof if scan_type == "deliver" else None,
    )

    return {
        "booking": booking.name,
        "status": new_status,
        "duplicate": False,
    }


def start_return(booking_name, user):
    """Create a return booking for an already delivered booking."""

    original = frappe.get_doc(
        "Booking",
        booking_name,
        for_update=True
    )

    # Verify booking ownership.
    if original.owner != user:
        frappe.throw(
            "Not your booking",
            frappe.PermissionError
        )

    if original.is_return:
        frappe.throw(
            "A return cannot be returned"
        )

    # Only delivered bookings can be returned.
    if current_status(original.name) != "Delivered":
        frappe.throw(
            "Only a delivered booking can be returned"
        )

    # Prevent multiple return bookings.
    if frappe.db.exists(
        "Booking",
        {"return_against": original.name}
    ):
        frappe.throw(
            "A return was already raised for this booking"
        )

    # Create the reverse booking.
    ret = frappe.get_doc(
        {
            "doctype": "Booking",
            "is_return": 1,
            "return_against": original.name,
            "booking_key": f"return:{original.name}",

            "sender_name": original.recipient_name,
            "sender_phone": original.recipient_phone,
            "sender_address": original.recipient_address,

            "origin_city": original.destination_city,

            "recipient_name": original.sender_name,
            "recipient_phone": original.sender_phone,
            "recipient_address": original.sender_address,

            "destination_city": original.origin_city,

            "weight_kg": original.weight_kg,
            "service_level": original.service_level,

            "amount": 0,
            "payment_status": "Not Needed",

            "origin_hub": original.destination_hub,
            "destination_hub": original.origin_hub,
        }
    ).insert(ignore_permissions=True)

    # Assign the original booking owner.
    frappe.db.set_value(
        "Booking",
        ret.name,
        "owner",
        original.owner
    )

    # Generate a barcode token for the return booking.
    ret.db_set(
        "token",
        make_token(ret.name, get_secret())
    )

    # Create the initial return event.
    add_event(
        ret,
        "return_request",
        "Return Requested"
    )

    return ret.name


def status_before_last(booking_name):
    """Get the previous status before a hold or failed delivery."""

    last_two = frappe.get_all(
        "Scan Event",
        filters={"booking": booking_name},
        fields=["status", "scan_type"],
        order_by="seq desc",
        limit=2,
    )

    # Check whether previous status exists.
    if len(last_two) < 2:
        frappe.throw(
            "Cannot resume: previous booking status not found"
        )

    # Ensure the latest event is a hold or failure.
    if last_two[0].scan_type not in (
        "hold",
        "fail_delivery",
    ):
        frappe.throw(
            "Cannot resume: latest event is not a hold or failure"
        )

    return last_two[1].status


def ops_action(booking_name, action, reason=""):
    """Handle hold, resume and failed-delivery operations."""

    booking = frappe.get_doc(
        "Booking",
        booking_name,
        for_update=True
    )

    status = current_status(booking.name)

    # Mark delivery as failed.
    if action == "fail_delivery" and status in FAILABLE:
        new_status = "Delivery Failed"

    # Put the booking on hold.
    elif action == "hold" and status in HOLDABLE:
        new_status = "On Hold"

    # Resume a held or failed booking.
    elif (
        action == "resume"
        and status in ("Delivery Failed", "On Hold")
    ):
        new_status = status_before_last(booking.name)

    else:
        frappe.throw(
            f"Cannot do '{action}' while the booking is '{status}'"
        )

    # Save the operational event.
    add_event(
        booking,
        action,
        new_status,
        note=reason,
        unique=True,
    )
