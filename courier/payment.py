
import frappe

from courier.scan import add_event, get_secret
from courier.signing import make_token
from razorpay_frappe.razorpay_integration.doctype.razorpay_order.razorpay_order import RazorpayOrder


def razorpay_key():
    return frappe.db.get_single_value("Razorpay Settings", "key_id")


def start_payment(booking):
    if not razorpay_key() and frappe.conf.get("developer_mode"):
        return {"key_id": None, "order_id": None}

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
        return {"key_id": razorpay_key(), "order_id": order_id}

    return RazorpayOrder.initiate(
        booking.amount,
        "INR",
        {"booking": booking.name},
        ref_dt="Booking",
        ref_dn=booking.name,
    )


def on_order_update(doc, method=None):
    if doc.ref_dt == "Booking" and doc.status == "Paid":
        mark_paid(doc)


def mark_paid(order):
    booking = frappe.get_doc("Booking", order.ref_dn, for_update=True)

    if booking.payment_status == "Paid":
        return

    booking.payment_status = "Paid"
    booking.razorpay_order_id = order.order_id
    booking.razorpay_payment_id = order.payment_id
    booking.token = make_token(booking.name, get_secret())

    booking.save(ignore_permissions=True)
    add_event(booking, "payment", "Booked & Paid")
