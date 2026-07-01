"""Permission helpers for Geo Attendance Log (read-only, role-based)."""

import frappe


def get_log_permission_query(user: str) -> str:
    """Restrict log visibility: Managers see all; employees see own."""
    if "Geo Attendance Manager" in frappe.get_roles(
        user
    ) or "System Manager" in frappe.get_roles(user):
        return ""
    employee = frappe.db.get_value("Employee", {"user_id": user}, "name")
    if employee:
        return f"`tabGeo Attendance Log`.employee = {frappe.db.escape(employee)}"
    return "1=0"


def has_log_permission(doc, ptype: str, user: str) -> bool:
    if ptype != "read":
        return False
    if "Geo Attendance Manager" in frappe.get_roles(
        user
    ) or "System Manager" in frappe.get_roles(user):
        return True
    employee = frappe.db.get_value("Employee", {"user_id": user}, "name")
    return employee == doc.employee
