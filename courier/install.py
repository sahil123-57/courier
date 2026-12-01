
import frappe


ROLES = [
    "Courier Manager",
    "Delivery Agent",
    "Courier Customer",
]


def create_roles():
    """Create the custom roles required by the Courier app."""

    for role_name in ROLES:

        # Check whether the role already exists.
        if frappe.db.exists("Role", role_name):
            continue

        # Create the role if it does not exist.
        role = frappe.get_doc({
            "doctype": "Role",
            "role_name": role_name,
        })

        role.insert(ignore_permissions=True)
