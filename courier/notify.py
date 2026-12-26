import frappe

from courier.calc import unique_emails

MESSAGES = {
    "Booked & Paid": "Your booking is confirmed and paid.",
    "Picked Up": "Your parcel has been picked up.",
    "In at Origin Hub": "Your parcel reached the {hub} hub.",
    "In Transit": "Your parcel left the {hub} hub and is in transit.",
    "In at Destination Hub": "Your parcel reached the {hub} hub.",
    "Out for Delivery": "Your parcel is out for delivery.",
    "Delivered": "Your parcel has been delivered.",
    "Delivery Failed": "We could not deliver your parcel. We will try again.",
    "On Hold": "Your parcel is on hold at the {hub} hub.",
}


def on_scan_event(doc, method=None):
    frappe.enqueue("courier.notify.send_email", event=doc.name, enqueue_after_commit=True)


def recipients_for(booking):
    return unique_emails([booking.owner, booking.get("sender_email"), booking.get("recipient_email")])


def send_email(event):
    ev = frappe.get_doc("Scan Event", event)
    booking = frappe.get_doc("Booking", ev.booking)
    hub = (ev.hub or "").replace(" Hub", "")
    line = MESSAGES.get(ev.status, "Your parcel is now: {status}.").format(hub=hub, status=ev.status)
    link = frappe.utils.get_url(f"/courier/track/{booking.name}")
    recipients = recipients_for(booking)
    if not recipients:
        return
    frappe.sendmail(
        recipients=recipients,
        subject=f"Booking {booking.name}: {ev.status}",
        message=f"<p>{line}</p><p>Booking {booking.name}, {booking.origin_city} to {booking.destination_city}.</p>"
                f"<p><a href=\"{link}\">Track your parcel</a></p>",
    )
