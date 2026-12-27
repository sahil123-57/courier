import frappe


def execute():
    for hub in frappe.get_all("Hub", fields=["name", "city", "country"]):
        if hub.country:
            continue
        countries = frappe.get_all("City", filters={"city_name": hub.city}, pluck="country")
        if countries:
            country = "IN" if "IN" in countries else countries[0]
            frappe.db.set_value("Hub", hub.name, "country", country, update_modified=False)
