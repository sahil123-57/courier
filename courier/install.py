import frappe

from courier import setup


def after_install():
    setup.seed()


def assign_customer_role(doc, method=None):
    """Anyone who signs up on the website becomes a customer."""
    if doc.user_type != "Website User":
        return
    current = [row.role for row in doc.get("roles", [])]
    if "Courier Customer" not in current:
        doc.add_roles("Courier Customer")