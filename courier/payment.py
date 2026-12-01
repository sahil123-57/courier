
import frappe

from courier.scan import add_event, get_secret
from courier.signing import make_token
from razorpay_frappe.razorpay_integration.doctype.razorpay_order.razorpay_order import RazorpayOrder


def razorpay_key():
    """Get Razorpay Key ID from Razorpay Settings."""

    return frappe.db.get_single_value(
        "Razorpay Settings",
        "key_id"
    )


def start_payment(booking):
    """Create a Razorpay order or reuse an existing pending order."""

    key_id = razorpay_key()

    # Developer mode without Razorpay credentials.
    if not key_id and frappe.conf.get("developer_mode"):
        return {
            "key_id": None,
            "order_id": None,
        }

    # Prevent creating another payment for an already-paid booking.
    if booking.payment_status == "Paid":
        return {
            "key_id": key_id,
            "order_id": booking.razorpay_order_id,
        }

    # Check whether a pending order already exists.
    order_id = frappe.db.get_value(
        "Razorpay Order",
        {
            "ref_dt": "Booking",
            "ref_dn": booking.name,
            "status": "Pending",
        },
        "order_id",
    )

    if order_id:
        return {
            "key_id": key_id,
            "order_id": order_id,
        }

    # Create a new Razorpay payment order.
    return RazorpayOrder.initiate(
        booking.amount,
        "INR",
        {"booking": booking.name},
        ref_dt="Booking",
        ref_dn=booking.name,
    )


def on_order_update(doc, method=None):
    """Handle Razorpay Order document updates."""

    if doc.ref_dt != "Booking":
        return

    if doc.status != "Paid":
        return

    mark_paid(doc)


def mark_paid(order):
    """Update booking after successful payment."""

    # Validate the Razorpay order.
    if order.ref_dt != "Booking":
        frappe.throw("Invalid payment reference")

    if order.status != "Paid":
        frappe.throw("Payment is not successful")

    if not order.ref_dn:
        frappe.throw("Booking reference is missing")

    # Check whether the booking exists.
    if not frappe.db.exists("Booking", order.ref_dn):
        frappe.throw("Booking not found")

    # Lock booking during payment processing.
    booking = frappe.get_doc(
        "Booking",
        order.ref_dn,
        for_update=True,
    )

    # Prevent duplicate payment processing.
    if booking.payment_status == "Paid":
        return

    # Generate barcode token.
    token = make_token(
        booking.name,
        get_secret()
    )

    # Update payment information.
    booking.db_set(
        "payment_status",
        "Paid"
    )

    booking.db_set(
        "razorpay_order_id",
        order.order_id
    )

    booking.db_set(
        "razorpay_payment_id",
        order.payment_id
    )

    booking.db_set(
        "token",
        token
    )

    # Create initial booking event.
    add_event(
        booking,
        "payment",
        "Booked & Paid"
    )
