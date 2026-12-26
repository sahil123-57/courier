import frappe
from frappe.utils.password import get_decrypted_password

from courier import state_machine
from courier.signing import make_token, read_token
from courier.state_machine import ScanError

FAILABLE = ("Out for Delivery", "Return Out for Delivery")
HOLDABLE = ("In at Origin Hub", "In at Destination Hub",
            "Return In at Pickup Hub", "Return In at Drop Hub")


def get_secret():
    secret = get_decrypted_password("Courier Settings", "Courier Settings", "signing_secret", raise_exception=False)
    if secret:
        return secret
    secret = frappe.conf.get("courier_secret") or frappe.generate_hash(length=40)
    settings = frappe.get_single("Courier Settings")
    settings.signing_secret = secret
    settings.save(ignore_permissions=True)
    return secret


def current_status(booking_name):
    last = frappe.get_all(
        "Scan Event",
        filters={"booking": booking_name},
        fields=["status"],
        order_by="seq desc",
        limit=1,
    )
    return last[0].status if last else "Unpaid"


def add_event(booking, scan_type, status, hub=None, proof=None, note=None, unique=False, signature=None):
    seq = frappe.db.count("Scan Event", {"booking": booking.name}) + 1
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
            "signature": signature,
            "note": note,
            "scan_key": key,
        }
    ).insert(ignore_permissions=True)
    booking.status=status
    booking.flags.allow_status_update=True
    booking.save(ignore_permissions=True)


def process_scan(token, scan_type, hub=None, proof=None, signature=None):
    name = read_token(token, get_secret())
    if not name or not frappe.db.exists("Booking", name):
        frappe.throw("Invalid barcode")

    booking = frappe.get_doc("Booking", name, for_update=True)

    if scan_type == "pickup" and not booking.is_return and booking.payment_status != "Paid":
        frappe.throw("Payment is not confirmed for this booking")

    direction = "Return" if booking.is_return else "Forward"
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

    if action == "duplicate":
        return {"booking": booking.name, "status": status, "duplicate": True}

    delivered = scan_type == "deliver"
    add_event(booking, scan_type, new_status, hub=hub, proof=proof if delivered else None,
              signature=signature if delivered else None)
    return {"booking": booking.name, "status": new_status, "duplicate": False}


def start_return(booking_name, user):
    original = frappe.get_doc("Booking", booking_name, for_update=True)
    if original.owner != user:
        frappe.throw("Not your booking", frappe.PermissionError)
    if original.is_return:
        frappe.throw("A return cannot be returned")
    if current_status(original.name) != "Delivered":
        frappe.throw("Only a delivered booking can be returned")
    if frappe.db.exists("Booking", {"return_against": original.name}):
        frappe.throw("A return was already raised for this booking")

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

    frappe.db.set_value("Booking", ret.name, "owner", original.owner)
    ret.reload()
    ret.token=make_token(ret.name,get_secret())
    ret.save(ignore_permissions=True)
    add_event(ret, "return_request", "Return Requested")
    return ret.name


def status_before_last(booking_name):
    last_two = frappe.get_all(
        "Scan Event",
        filters={"booking": booking_name},
        fields=["status"],
        order_by="seq desc",
        limit=2,
    )
    return last_two[1].status


def ops_action(booking_name, action, reason=""):
    booking = frappe.get_doc("Booking", booking_name, for_update=True)
    status = current_status(booking.name)

    if action == "fail_delivery" and status in FAILABLE:
        new_status = "Delivery Failed"
    elif action == "hold" and status in HOLDABLE:
        new_status = "On Hold"
    elif action == "resume" and status in ("Delivery Failed", "On Hold"):
        new_status = status_before_last(booking.name)
    else:
        frappe.throw(f"Cannot do '{action}' while the booking is '{status}'")

    add_event(booking, action, new_status, note=reason, unique=True)
