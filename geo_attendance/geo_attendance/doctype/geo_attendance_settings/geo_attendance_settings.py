"""Geo Attendance Settings singleton controller."""

import frappe
from frappe.model.document import Document


class GeoAttendanceSettings(Document):
    """Singleton settings document for the Geo Attendance application."""

    def on_update(self):
        frappe.cache().delete_key("geo_attendance_settings")
