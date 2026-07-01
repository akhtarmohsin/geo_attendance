"""Geo Attendance Log DocType controller — immutable audit trail."""

import frappe
from frappe import _
from frappe.model.document import Document


class GeoAttendanceLog(Document):
    """Immutable audit record for every geo-attendance check-in attempt."""

    def before_save(self):
        # Prevent modification of existing records
        if not self.is_new():
            frappe.throw(_("Geo Attendance Log records cannot be modified."))

    def on_trash(self):
        frappe.throw(_("Geo Attendance Log records cannot be deleted."))
