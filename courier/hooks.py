app_name = "courier"
app_title = "Courier"
app_publisher = "Sahil"
app_description = "Courier booking, scanning and tracking"
app_email = "sahil@example.com"
app_license = "MIT"

# Needs the Razorpay app for payments
required_apps = ["razorpay_frappe"]

# Runs once when the app is installed: creates roles, rates, locations and the signing secret
after_install = "courier.install.after_install"

doc_events = {
    # A new website user becomes a Courier Customer
    "User": {"after_insert": "courier.install.assign_customer_role"},
    # Every scan sends an email to the customer
    "Scan Event": {"after_insert": "courier.notify.on_scan_event"},
    # A paid Razorpay order confirms the booking
    "Razorpay Order": {"on_update": "courier.payment.on_order_update"},
}

# Every URL under /courier opens the Vue app, so page refreshes keep working
website_route_rules = [
    {"from_route": "/courier/<path:app_path>", "to_route": "courier"},
]

# Where each role lands after login
role_home_page = {
    "Courier Customer": "courier",
    "Delivery Agent": "courier/scan",
}
