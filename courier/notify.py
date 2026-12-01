
import frappe


def on_scan_event(doc, method=None):
    """Queue an email after a Scan Event is committed."""
    if not doc.name or not doc.booking:
        return

    frappe.enqueue(
        "courier.notify.send_email",
        event=doc.name,
        enqueue_after_commit=True,
    )


def send_email(event):
    """Send a booking status update to the booking owner."""
    if not event:
        return

    # Fetch the Scan Event document.
    ev = frappe.get_doc("Scan Event", event)

    if not ev.booking:
        return

    # Get the owner of the related Booking.
    owner = frappe.db.get_value(
        "Booking",
        ev.booking,
        "owner",
    )

    # Do not attempt to send an email if no recipient exists.
    if not owner:
        return

    # Send the booking status notification.
    frappe.sendmail(
        recipients=[owner],
        subject=f"Booking {ev.booking}: {ev.status}",
        message=(
            f"Your booking {ev.booking} "
            f"is now: {ev.status}"
        ),
    )
