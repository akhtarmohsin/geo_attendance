"""Cache management for Geo Attendance."""

import frappe


def refresh_geo_fence_cache():
    """Hourly scheduled task — clear geo fence caches so stale data doesn't persist."""
    frappe.cache().delete_keys("geo_fence_*")
    frappe.cache().delete_keys("employee_geo_assignments_*")
    frappe.cache().delete_key("all_active_geo_fences")
    frappe.cache().delete_key("geo_attendance_settings")
