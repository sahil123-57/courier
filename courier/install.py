import frappe

from courier import setup


def after_install():
    setup.seed()


def assign_customer_role(doc, method=None):
    """Anyone who signs up on the website becomes a customer."""
    if doc.user_type == "Website User" and not doc.has_role("Courier Customer"):
        doc.add_roles("Courier Customer")
