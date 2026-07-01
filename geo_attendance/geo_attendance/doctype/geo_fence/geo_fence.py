"""Geo Fence DocType controller."""

import frappe
from frappe import _
from frappe.model.document import Document


class GeoFence(Document):
    """Represents a geo-fenced location for attendance validation."""

    def validate(self):
        self._validate_coordinates()
        self._validate_radius()

    def _validate_coordinates(self):
        if not (-90 <= self.latitude <= 90):
            frappe.throw(_("Latitude must be between -90 and 90 degrees."))
        if not (-180 <= self.longitude <= 180):
            frappe.throw(_("Longitude must be between -180 and 180 degrees."))

    def _validate_radius(self):
        if self.radius <= 0:
            frappe.throw(_("Radius must be a positive value in meters."))
        if self.radius > 50000:
            frappe.throw(_("Radius cannot exceed 50,000 meters (50 km)."))

    def on_update(self):
        frappe.cache().delete_key(f"geo_fence_{self.name}")
        frappe.cache().delete_key("all_active_geo_fences")

    def on_trash(self):
        # Prevent deletion if assignments exist
        assignments = frappe.get_all(
            "Employee Geo Assignment",
            filters={"geo_fence": self.name, "active": 1},
            limit=1,
        )
        if assignments:
            frappe.throw(
                _(
                    "Cannot delete Geo Fence {0} because it has active employee assignments."
                ).format(self.name)
            )
