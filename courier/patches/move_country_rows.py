"""Frappe already has a DocType called Country. Older versions of this app also
used that name, so imported countries (named by ISO code, such as "IN") were
mixed into Frappe's own table and broke `bench migrate`.

Step 1 (before the schema sync): set our rows aside and remove them from Frappe's table.
Step 2 (after the sync): put them in the new Courier Country table.
"""

import frappe

BACKUP = "tabCourier Country Backup"
COLUMNS = ["country_name", "country_code", "iso3_code", "phone_code", "currency", "active"]


def set_aside():
    if not frappe.db.has_column("Country", "country_code"):
        return
    # Table changes must go through sql_ddl. frappe.db.sql refuses them.
    frappe.db.sql_ddl(f"CREATE TABLE IF NOT EXISTS `{BACKUP}` AS SELECT * FROM `tabCountry` WHERE `name` = `country_code`")
    frappe.db.sql("DELETE FROM `tabCountry` WHERE `name` = `country_code`")
    frappe.db.commit()


def bring_back():
    if not frappe.db.table_exists("Courier Country Backup"):
        return
    available = [c for c in COLUMNS if frappe.db.has_column("Courier Country Backup", c)]
    base = ["name", "owner", "creation", "modified", "modified_by", "docstatus", "idx"]
    cols = ", ".join(f"`{c}`" for c in base + available)
    frappe.db.sql(f"INSERT IGNORE INTO `tabCourier Country` ({cols}) SELECT {cols} FROM `{BACKUP}`")
    frappe.db.commit()
    frappe.db.sql_ddl(f"DROP TABLE IF EXISTS `{BACKUP}`")
