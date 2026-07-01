"""
Post-install and post-migrate setup for Geo Attendance.
Creates roles, default settings, and custom fields.
"""

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields


ROLES = [
    {
        "doctype": "Role",
        "role_name": "Geo Attendance Manager",
        "desk_access": 1,
    },
    {
        "doctype": "Role",
        "role_name": "Geo Attendance User",
        "desk_access": 1,
    },
]

CUSTOM_FIELDS = {
    "Employee Checkin": [
        # latitude and longitude already exist in HRMS Employee Checkin
        {
            "fieldname": "geo_section",
            "fieldtype": "Section Break",
            "label": "Geo Attendance",
            "insert_after": "device_id",
        },
        {
            "fieldname": "geo_col_break1",
            "fieldtype": "Column Break",
            "insert_after": "longitude",
        },
        {
            "fieldname": "gps_accuracy",
            "fieldtype": "Float",
            "label": "GPS Accuracy (meters)",
            "precision": "2",
            "insert_after": "geo_col_break1",
        },
        {
            "fieldname": "geo_fence",
            "fieldtype": "Link",
            "label": "Geo Fence",
            "options": "Geo Fence",
            "insert_after": "gps_accuracy",
        },
        {
            "fieldname": "geo_section2",
            "fieldtype": "Section Break",
            "insert_after": "geo_fence",
        },
        {
            "fieldname": "distance_from_fence",
            "fieldtype": "Float",
            "label": "Distance from Fence (m)",
            "precision": "2",
            "insert_after": "geo_section2",
        },
        {
            "fieldname": "geo_validation_status",
            "fieldtype": "Select",
            "label": "Geo Validation Status",
            "options": "\nPending\nSuccess\nFailed\nBypassed\nError",
            "insert_after": "distance_from_fence",
            "in_list_view": 1,
        },
        {
            "fieldname": "geo_col_break2",
            "fieldtype": "Column Break",
            "insert_after": "geo_validation_status",
        },
        {
            "fieldname": "geo_validation_message",
            "fieldtype": "Small Text",
            "label": "Geo Validation Message",
            "insert_after": "geo_col_break2",
        },
        {
            "fieldname": "browser",
            "fieldtype": "Data",
            "label": "Browser",
            "insert_after": "geo_validation_message",
        },
        {
            "fieldname": "ip_address",
            "fieldtype": "Data",
            "label": "IP Address",
            "insert_after": "browser",
        },
        {
            "fieldname": "map_snapshot_url",
            "fieldtype": "Data",
            "label": "Map Snapshot URL",
            "insert_after": "ip_address",
        },
    ],
}


def after_install():
    """Runs once after `bench install-app geo_attendance`."""
    _create_roles()
    _create_custom_fields()
    _create_default_settings()
    _create_module_def()
    frappe.db.commit()
    print("✅ Geo Attendance installed successfully.")


def after_migrate():
    """Runs after every `bench migrate`."""
    _create_custom_fields()
    frappe.db.commit()


def before_uninstall():
    """Cleanup before app is removed."""
    _remove_custom_fields()
    frappe.db.commit()


# ── Private helpers ──────────────────────────────────────────────────────────


def _create_roles():
    for role_def in ROLES:
        if not frappe.db.exists("Role", role_def["role_name"]):
            doc = frappe.get_doc(role_def)
            doc.flags.ignore_permissions = True
            doc.insert()


def _create_custom_fields():
    try:
        create_custom_fields(CUSTOM_FIELDS, ignore_validate=True)
    except Exception:
        frappe.log_error(frappe.get_traceback(), "Geo Attendance Custom Fields")


def _remove_custom_fields():
    # Only remove fields we added (not latitude/longitude which belong to HRMS)
    _skip = {"latitude", "longitude"}
    for fieldname in [
        f["fieldname"]
        for f in CUSTOM_FIELDS.get("Employee Checkin", [])
        if f["fieldname"] not in _skip
    ]:
        cf = frappe.db.get_value(
            "Custom Field", {"dt": "Employee Checkin", "fieldname": fieldname}
        )
        if cf:
            frappe.delete_doc("Custom Field", cf, ignore_permissions=True)


def _create_default_settings():
    if not frappe.db.exists("Geo Attendance Settings", "Geo Attendance Settings"):
        settings = frappe.get_doc(
            {
                "doctype": "Geo Attendance Settings",
                "enable_geo_attendance": 1,
                "default_radius": 100,
                "gps_accuracy_threshold": 100,
                "retry_count": 3,
                "gps_timeout": 15000,
                "enable_browser_gps": 1,
                "enable_mobile_gps": 1,
                "allow_mock_location": 0,
                "allow_offline_attendance": 0,
                "allow_wfh_bypass": 1,
                "allow_on_duty_bypass": 1,
                "allow_field_employee_bypass": 1,
                "ignore_on_holidays": 1,
                "ignore_on_weekly_off": 1,
                "enable_email_alerts": 1,
                "enable_auto_attendance": 0,
                "enable_audit_log": 1,
                "map_provider": "OpenStreetMap",
                "leaflet_tile_url": "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
            }
        )
        settings.flags.ignore_permissions = True
        settings.insert()


def _create_module_def():
    if not frappe.db.exists("Module Def", "Geo Attendance"):
        frappe.get_doc(
            {
                "doctype": "Module Def",
                "module_name": "Geo Attendance",
                "app_name": "geo_attendance",
            }
        ).insert(ignore_permissions=True)
