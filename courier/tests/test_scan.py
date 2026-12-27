import frappe

try:
    from frappe.tests import IntegrationTestCase as BaseTestCase
except ImportError:
    from frappe.tests.utils import FrappeTestCase as BaseTestCase

from courier import scan
from courier.scan import current_status, process_scan, start_return
from courier.signing import make_token


def use_test_secret(test):
    settings = frappe.get_single("Courier Settings")
    original = settings.get_password("signing_secret", raise_exception=False)
    settings.signing_secret = "test-secret"
    settings.save(ignore_permissions=True)

    def restore():
        again = frappe.get_single("Courier Settings")
        again.signing_secret = original or ""
        again.save(ignore_permissions=True)

    test.addCleanup(restore)


def make_hub(name, city):
    if not frappe.db.exists("Hub", name):
        frappe.get_doc({"doctype": "Hub", "hub_name": name, "city": city}).insert()
    return name


def pay_booking(booking, payment_id="pay_test"):
    order = frappe.get_doc(
        doctype="Razorpay Order",
        order_id=frappe.generate_hash(length=10),
        amount=300,
        currency="INR",
        status="Pending",
        ref_dt="Booking",
        ref_dn=booking.name,
        meta_data="{}",
    ).insert()
    order.status = "Paid"
    order.payment_id = payment_id
    order.save()
    return order


def make_booking(paid=True):
    booking = frappe.get_doc(
        {
            "doctype": "Booking",
            "sender_name": "Meena",
            "origin_city": "Delhi",
            "recipient_name": "Ravi",
            "destination_city": "Pune",
            "weight_kg": 2,
            "amount": 300,
            "origin_hub": make_hub("Delhi Hub", "Delhi"),
            "destination_hub": make_hub("Pune Hub", "Pune"),
        }
    ).insert()
    if paid:
        pay_booking(booking)
        booking.reload()
    return booking


def do_scan(booking, scan_type, hub=None):
    return process_scan(make_token(booking.name, "test-secret"), scan_type, hub)


def walk_forward(booking):
    do_scan(booking, "pickup")
    do_scan(booking, "hub_in", "Delhi Hub")
    do_scan(booking, "hub_out", "Delhi Hub")
    do_scan(booking, "hub_in", "Pune Hub")
    do_scan(booking, "hub_out", "Pune Hub")
    do_scan(booking, "deliver")


class TestScans(BaseTestCase):
    def setUp(self):
        use_test_secret(self)

    def test_full_forward_flow(self):
        booking = make_booking()
        walk_forward(booking)
        self.assertEqual(current_status(booking.name), "Delivered")
        events = frappe.get_all("Scan Event", {"booking": booking.name})
        self.assertEqual(len(events), 7)

    def test_wrong_hub_rejected(self):
        booking = make_booking()
        do_scan(booking, "pickup")
        self.assertRaises(frappe.ValidationError, do_scan, booking, "hub_in", "Pune Hub")

    def test_double_scan_makes_one_event(self):
        booking = make_booking()
        do_scan(booking, "pickup")
        again = do_scan(booking, "pickup")
        self.assertTrue(again["duplicate"])
        count = frappe.db.count("Scan Event", {"booking": booking.name, "status": "Picked Up"})
        self.assertEqual(count, 1)

    def test_no_pickup_before_payment(self):
        booking = make_booking(paid=False)
        booking.token=make_token(booking.name,"test-secret")
        booking.save(ignore_permissions=True)
        self.assertRaises(frappe.ValidationError, do_scan, booking, "pickup")

        pay_booking(booking)
        do_scan(booking, "pickup")
        self.assertEqual(current_status(booking.name), "Picked Up")
    def test_repeated_payment_confirmation_does_not_pay_twice(self):
        booking = make_booking(paid=False)
        order = pay_booking(booking)
        order.save()
        order.save()
        count = frappe.db.count("Scan Event", {"booking": booking.name, "status": "Booked & Paid"})
        self.assertEqual(count, 1)
    def test_status_cannot_be_edited(self):
        booking = make_booking()
        booking.status = "Delivered"
        self.assertRaises(frappe.ValidationError, booking.save)

    def test_scan_events_cannot_be_deleted(self):
        booking = make_booking()
        event = frappe.get_all("Scan Event", {"booking": booking.name}, pluck="name")[0]
        self.assertRaises(frappe.ValidationError, frappe.delete_doc, "Scan Event", event, force=True)

    def test_return_is_a_second_booking_with_swapped_hubs(self):
        booking = make_booking()
        walk_forward(booking)
        ret = frappe.get_doc("Booking", start_return(booking.name, booking.owner))

        self.assertTrue(ret.is_return)
        self.assertEqual(ret.return_against, booking.name)
        self.assertEqual(ret.origin_hub, "Pune Hub")
        self.assertEqual(ret.destination_hub, "Delhi Hub")
        self.assertEqual(ret.sender_name, booking.recipient_name)
        self.assertEqual(ret.recipient_name, booking.sender_name)
        self.assertEqual(current_status(booking.name), "Delivered")

        def ret_scan(scan_type, hub=None):
            return process_scan(ret.token, scan_type, hub)

        ret_scan("pickup")
        self.assertRaises(frappe.ValidationError, ret_scan, "hub_in", "Delhi Hub")
        ret_scan("hub_in", "Pune Hub")
        ret_scan("hub_out", "Pune Hub")
        ret_scan("hub_in", "Delhi Hub")
        ret_scan("hub_out", "Delhi Hub")
        ret_scan("deliver")
        self.assertEqual(current_status(ret.name), "Returned")
        self.assertEqual(current_status(booking.name), "Delivered")

    def test_a_booking_can_only_be_returned_once(self):
        booking = make_booking()
        walk_forward(booking)
        start_return(booking.name, booking.owner)
        self.assertRaises(frappe.ValidationError, start_return, booking.name, booking.owner)

    def test_a_return_cannot_be_returned(self):
        booking = make_booking()
        walk_forward(booking)
        ret_name = start_return(booking.name, booking.owner)
        self.assertRaises(frappe.ValidationError, start_return, ret_name, booking.owner)

    def test_cannot_return_before_delivery(self):
        booking = make_booking()
        self.assertRaises(frappe.ValidationError, start_return, booking.name, booking.owner)
class TestExceptions(BaseTestCase):
    def setUp(self):
        use_test_secret(self)

    def out_for_delivery_booking(self):
        booking = make_booking()
        do_scan(booking, "pickup")
        do_scan(booking, "hub_in", "Delhi Hub")
        do_scan(booking, "hub_out", "Delhi Hub")
        do_scan(booking, "hub_in", "Pune Hub")
        do_scan(booking, "hub_out", "Pune Hub")
        return booking

    def test_failed_delivery_blocks_scan_until_resumed(self):
        booking = self.out_for_delivery_booking()
        scan.ops_action(booking.name, "fail_delivery", "Nobody home")
        self.assertEqual(current_status(booking.name), "Delivery Failed")
        self.assertRaises(frappe.ValidationError, do_scan, booking, "deliver")

        scan.ops_action(booking.name, "resume")
        self.assertEqual(current_status(booking.name), "Out for Delivery")
        do_scan(booking, "deliver")
        self.assertEqual(current_status(booking.name), "Delivered")

    def test_can_fail_twice(self):
        booking = self.out_for_delivery_booking()
        for _ in range(2):
            scan.ops_action(booking.name, "fail_delivery", "Not available")
            scan.ops_action(booking.name, "resume")
        self.assertEqual(current_status(booking.name), "Out for Delivery")

    def test_hold_and_resume_at_hub(self):
        booking = make_booking()
        do_scan(booking, "pickup")
        do_scan(booking, "hub_in", "Delhi Hub")
        scan.ops_action(booking.name, "hold", "Damaged packaging")
        self.assertRaises(frappe.ValidationError, do_scan, booking, "hub_out", "Delhi Hub")
        scan.ops_action(booking.name, "resume")
        do_scan(booking, "hub_out", "Delhi Hub")
        self.assertEqual(current_status(booking.name), "In Transit")

    def test_cannot_fail_a_booking_that_is_not_out_for_delivery(self):
        booking = make_booking()
        self.assertRaises(frappe.ValidationError, scan.ops_action, booking.name, "fail_delivery", "x")


class TestProof(BaseTestCase):
    def setUp(self):
        use_test_secret(self)

    def test_proof_is_kept_only_on_the_delivered_scan(self):
        booking = make_booking()
        token = make_token(booking.name, "test-secret")
        process_scan(token, "pickup", None, "/private/files/ignored.jpg")
        process_scan(token, "hub_in", "Delhi Hub")
        process_scan(token, "hub_out", "Delhi Hub")
        process_scan(token, "hub_in", "Pune Hub")
        process_scan(token, "hub_out", "Pune Hub")
        process_scan(token, "deliver", None, "https://example.com/proof.jpg")

        events = frappe.get_all("Scan Event", {"booking": booking.name}, ["status", "proof"])
        proofs = {e.status: e.proof for e in events}
        self.assertFalse(proofs["Picked Up"])
        self.assertEqual(proofs["Delivered"], "https://example.com/proof.jpg")


def make_user(email, role):
    if not frappe.db.exists("User", email):
        frappe.get_doc(
            {
                "doctype": "User",
                "email": email,
                "first_name": email.split("@")[0],
                "send_welcome_email": 0,
                "roles": [{"role": role}],
            }
        ).insert(ignore_permissions=True)
    return email


class TestApiAccess(BaseTestCase):
    def setUp(self):
        use_test_secret(self)
        self.owner = make_user("owner.test@example.com", "Courier Customer")
        self.other = make_user("other.test@example.com", "Courier Customer")

    def tearDown(self):
        frappe.set_user("Administrator")

    def booking_owned_by_owner(self, paid=True):
        booking = make_booking(paid=paid)
        frappe.db.set_value("Booking", booking.name, "owner", self.owner)
        return booking

    def test_owner_can_track_own_booking(self):
        from courier import api

        booking = self.booking_owned_by_owner()
        frappe.set_user(self.owner)
        result = api.track_booking(booking.name)
        self.assertEqual(result["status"], "Booked & Paid")

    def test_other_customer_cannot_track_it(self):
        from courier import api

        booking = self.booking_owned_by_owner()
        frappe.set_user(self.other)
        self.assertRaises(frappe.PermissionError, api.track_booking, booking.name)

    def test_other_customer_cannot_get_the_label(self):
        from courier import api

        booking = self.booking_owned_by_owner()
        frappe.set_user(self.other)
        self.assertRaises(frappe.PermissionError, api.get_label, booking.name)

    def test_other_customer_cannot_start_a_return(self):
        from courier import api

        booking = self.booking_owned_by_owner()
        frappe.set_user(self.other)
        self.assertRaises(frappe.PermissionError, api.raise_return, booking.name)

    def test_customer_list_shows_only_own_bookings(self):
        from courier import api

        booking = self.booking_owned_by_owner()
        frappe.set_user(self.other)
        names = [p.name for p in api.my_bookings()]
        self.assertNotIn(booking.name, names)

    def test_label_is_refused_before_payment(self):
        from courier import api

        booking = self.booking_owned_by_owner(paid=False)
        frappe.set_user(self.owner)
        self.assertRaises(frappe.ValidationError, api.get_label, booking.name)

    def test_guest_cannot_use_customer_endpoints(self):
        from courier import api

        frappe.set_user("Guest")
        self.assertRaises(frappe.PermissionError, api.my_bookings)
        self.assertRaises(frappe.PermissionError, api.get_quote, "Delhi", "Pune", "Standard", 2)

    def test_customer_cannot_scan(self):
        from courier import api

        frappe.set_user(self.owner)
        self.assertRaises(frappe.PermissionError, api.scan_booking, "anything", "pickup")

    def test_customer_cannot_use_ops_actions(self):
        from courier import api

        booking = self.booking_owned_by_owner()
        frappe.set_user(self.owner)
        self.assertRaises(frappe.PermissionError, api.ops_action, booking.name, "hold", "x")


class TestPaymentHook(BaseTestCase):
    def setUp(self):
        use_test_secret(self)

    def new_order(self, booking, status="Pending"):
        return frappe.get_doc(
            doctype="Razorpay Order",
            order_id=frappe.generate_hash(length=10),
            amount=300,
            currency="INR",
            status=status,
            ref_dt="Booking",
            ref_dn=booking.name,
            meta_data="{}",
        ).insert()

    def test_pending_order_does_not_pay_the_booking(self):
        booking = make_booking(paid=False)
        self.new_order(booking)
        booking.reload()
        self.assertEqual(booking.payment_status, "Unpaid")
        self.assertFalse(booking.token)

    def test_failed_order_does_not_pay_the_booking(self):
        booking = make_booking(paid=False)
        order = self.new_order(booking)
        order.status = "Failed"
        order.save()
        booking.reload()
        self.assertEqual(booking.payment_status, "Unpaid")

    def test_paid_order_pays_the_booking_once(self):
        booking = make_booking(paid=False)
        order = self.new_order(booking)
        order.status = "Paid"
        order.payment_id = "pay_1"
        order.save()
        order.save()
        booking.reload()
        self.assertEqual(booking.payment_status, "Paid")
        self.assertEqual(booking.razorpay_payment_id, "pay_1")
        self.assertEqual(booking.razorpay_order_id, order.order_id)
        self.assertTrue(booking.token)
        count = frappe.db.count("Scan Event", {"booking": booking.name, "status": "Booked & Paid"})
        self.assertEqual(count, 1)

    def test_starting_payment_twice_reuses_the_pending_order(self):
        from courier import payment

        booking = make_booking(paid=False)
        order = self.new_order(booking)
        frappe.db.set_single_value("Razorpay Settings", "key_id", "rzp_test_x")
        result = payment.start_payment(booking)
        self.assertEqual(result["order_id"], order.order_id)
        self.assertEqual(frappe.db.count("Razorpay Order", {"ref_dt": "Booking", "ref_dn": booking.name}), 1)
