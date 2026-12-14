app_name = "courier"
app_title = "Courier"
app_publisher = "Sahil"
app_description = "Courier booking, scanning and tracking"
app_email = "sahil@example.com"
app_license = "MIT"

required_apps = ["razorpay_frappe"]

after_install = "courier.install.after_install"

doc_events = {
    "User": {"after_insert": "courier.install.assign_customer_role"},
    "Scan Event": {"after_insert": "courier.notify.on_scan_event"},
    "Razorpay Order": {"on_update": "courier.payment.on_order_update"},
}

# Let the Vue router handle every URL under /courier, so deep links such as
# /courier/track/BKG-00001 survive a page refresh.
website_route_rules = [
    {"from_route": "/courier/<path:app_path>", "to_route": "courier"},
]

# Where each role lands after login
role_home_page = {
    "Courier Customer": "courier",
    "Delivery Agent": "courier/scan",
}
