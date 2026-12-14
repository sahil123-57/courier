
import frappe

from courier.scan import add_event, get_secret
from courier.signing import make_token


def _field(meta, names):
    return next((n for n in names if meta.has_field(n)), None)


def razorpay_credentials():
    """(key id, key secret) from Razorpay Settings.

    Two apps can provide that DocType: one names the fields key_id and
    key_secret, the other api_key and api_secret. Use whichever this site has.
    """
    meta = frappe.get_meta("Razorpay Settings")
    key_field = _field(meta, ("key_id", "api_key"))
    secret_field = _field(meta, ("key_secret", "api_secret"))
    if not key_field or not secret_field:
        return None, None
    settings = frappe.get_doc("Razorpay Settings")
    return settings.get(key_field), settings.get_password(secret_field, raise_exception=False)


def razorpay_key():
    return razorpay_credentials()[0]


def razorpay_client():
    import razorpay

    key, secret = razorpay_credentials()
    if not (key and secret):
        frappe.throw("Razorpay keys are missing. Add them in Razorpay Settings.")
    return razorpay.Client(auth=(key, secret))


def start_payment(booking):
    if not razorpay_key() and frappe.conf.get("developer_mode"):
        return {"key_id": None, "order_id": None}

    order_id = frappe.db.get_value(
        "Razorpay Order",
        {"ref_dt": "Booking", "ref_dn": booking.name, "status": "Pending"},
        "order_id",
    )
    if order_id:
        return {"key_id": razorpay_key(), "order_id": order_id}

    client = razorpay_client()
    created = client.order.create(data={"amount": int(round(float(booking.amount) * 100)), "currency": "INR"})
    frappe.get_doc(
        doctype="Razorpay Order",
        order_id=created["id"],
        amount=booking.amount,
        currency="INR",
        meta_data=frappe.as_json({"booking": booking.name}, indent=2),
        status="Pending",
        ref_dt="Booking",
        ref_dn=booking.name,
    ).insert(ignore_permissions=True)
    return {"key_id": client.auth[0], "order_id": created["id"]}


def confirm_checkout(order_id, payment_id, signature):
    """The browser reports a finished checkout. Verify Razorpay's signature, then mark the order paid."""
    import razorpay

    try:
        razorpay_client().utility.verify_payment_signature(
            {"razorpay_order_id": order_id, "razorpay_payment_id": payment_id, "razorpay_signature": signature}
        )
    except razorpay.errors.SignatureVerificationError:
        frappe.throw("The payment signature could not be verified.")

    name = frappe.db.get_value("Razorpay Order", {"order_id": order_id}, "name")
    if not name:
        frappe.throw("This payment does not match any order.")
    order = frappe.get_doc("Razorpay Order", name)
    if order.status != "Paid":
        order.status = "Paid"
        order.payment_id = payment_id
        order.save(ignore_permissions=True)  # the on_update hook confirms the booking
    return order


def sync_order(order):
    """Ask Razorpay whether this order has a captured payment."""
    payments = razorpay_client().order.payments(order.order_id).get("items", [])
    captured = next((p for p in payments if p.get("status") == "captured"), None)
    if captured:
        order.status = "Paid"
        order.payment_id = captured.get("id")
        order.save(ignore_permissions=True)


def on_order_update(doc, method=None):
    """Runs whenever a Razorpay Order is saved, for example by the webhook."""
    if doc.ref_dt == "Booking" and doc.status == "Paid":
        process_payment(doc.ref_dn, sync=False)


def process_payment(booking_name, sync=True):
    """The one place that confirms a payment.

    The webhook, the checkout success handler and the Sync payment button all
    call this. With sync=True it first asks Razorpay for the latest status.
    """
    booking = frappe.get_doc("Booking", booking_name)
    if booking.payment_status in ("Paid", "Not Needed"):
        return {"success": True}

    order_name = frappe.db.get_value(
        "Razorpay Order", {"ref_dt": "Booking", "ref_dn": booking_name}, "name", order_by="creation desc"
    )
    if not order_name:
        return {"success": False, "message": "No payment has been started for this booking"}

    order = frappe.get_doc("Razorpay Order", order_name)
    if order.status != "Paid" and sync and razorpay_key():
        try:
            sync_order(order)
            order.reload()
        except Exception:
            frappe.log_error(title="Courier: could not sync Razorpay order")

    if order.status == "Paid":
        mark_paid(order)
        return {"success": True}
    return {"success": False, "message": "Payment confirmation is pending"}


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
