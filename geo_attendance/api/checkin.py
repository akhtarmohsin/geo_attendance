"""
Hooks and API endpoints for Employee Checkin geo-validation.
Called from hooks.py doc_events for Employee Checkin.
"""

from typing import Optional

import frappe
from frappe import _
from frappe.utils import now_datetime, nowdate

from geo_attendance.api.geo_utils import (
    get_settings,
    is_holiday_or_off,
    is_remote_work_day,
    validate_location_against_fences,
)


# ---------------------------------------------------------------------------
# Frappe doc_event hooks
# ---------------------------------------------------------------------------


def validate_geo_checkin(doc, method=None):
    """
    Called via before_insert on Employee Checkin.
    Validates GPS coordinates against assigned geo-fences and either allows
    or rejects the check-in.
    """
    settings = get_settings()
    if not settings.enable_geo_attendance:
        return

    employee = doc.employee
    date = nowdate()

    # Skip if no GPS data was supplied (manual entry by admin)
    if not doc.latitude and not doc.longitude:
        doc.geo_validation_status = "Bypassed"
        doc.geo_validation_message = "No GPS coordinates provided — manual entry."
        return

    # Holiday / off bypass
    is_off, off_reason = is_holiday_or_off(employee, date)
    if is_off:
        _apply_bypass(doc, off_reason)
        return

    # Remote work bypass
    is_remote, remote_reason = is_remote_work_day(employee, date)
    if is_remote:
        _apply_bypass(doc, remote_reason)
        return

    # Core geo-fence validation
    result = validate_location_against_fences(
        employee=employee,
        latitude=doc.latitude,
        longitude=doc.longitude,
        accuracy=doc.gps_accuracy or 0,
        date=date,
    )

    doc.geo_validation_status = result["status"]
    doc.geo_validation_message = result["message"]
    doc.geo_fence = result.get("geo_fence")
    doc.distance_from_fence = result.get("distance")

    # Capture device / network meta from request
    _capture_device_info(doc)

    if result["status"] == "Failed":
        frappe.throw(
            _(result["message"]),
            title=_("Geo-Fence Validation Failed"),
        )


def log_checkin_audit(doc, method=None):
    """
    Called via after_insert on Employee Checkin.
    Creates an immutable Geo Attendance Log record for audit purposes.
    """
    settings = get_settings()
    if not settings.enable_audit_log:
        return

    try:
        log = frappe.new_doc("Geo Attendance Log")
        log.employee = doc.employee
        log.employee_name = doc.employee_name
        log.log_type = doc.log_type
        log.latitude = doc.latitude
        log.longitude = doc.longitude
        log.accuracy = doc.gps_accuracy
        log.distance_from_fence = doc.distance_from_fence
        log.geo_fence = doc.geo_fence
        log.validation_status = doc.geo_validation_status or "Pending"
        log.validation_message = doc.geo_validation_message
        log.device_type = getattr(doc, "device_type", None)
        log.browser = doc.browser
        log.ip_address = doc.ip_address
        log.device_id = doc.device_id
        log.checkin_ref = doc.name
        log.timestamp = doc.time or now_datetime()
        log.user = frappe.session.user

        # Snapshot fence coords for historical accuracy
        if doc.geo_fence:
            fence = frappe.db.get_value(
                "Geo Fence",
                doc.geo_fence,
                ["latitude", "longitude", "radius"],
                as_dict=True,
            )
            if fence:
                log.fence_latitude = fence.latitude
                log.fence_longitude = fence.longitude
                log.fence_radius = fence.radius

        log.flags.ignore_permissions = True
        log.insert()

        # Fire notifications on failure
        if log.validation_status == "Failed":
            frappe.enqueue(
                "geo_attendance.api.notifications.send_failed_checkin_alert",
                queue="short",
                checkin_doc=doc.as_dict(),
                log_name=log.name,
                now=frappe.flags.in_test,
            )

    except Exception:
        frappe.log_error(frappe.get_traceback(), "Geo Attendance Log Creation Failed")


# ---------------------------------------------------------------------------
# REST API — whitelisted
# ---------------------------------------------------------------------------


@frappe.whitelist()
def validate_attendance(
    employee: str, latitude: float, longitude: float, accuracy: float = 0
) -> dict:
    """
    REST endpoint to validate attendance without creating a checkin.
    Useful for the mobile app pre-check before the user taps 'Check In'.
    """
    frappe.only_for(
        ["Geo Attendance Manager", "Geo Attendance User", "HR Manager", "Employee"]
    )

    return validate_location_against_fences(
        employee=employee,
        latitude=float(latitude),
        longitude=float(longitude),
        accuracy=float(accuracy),
    )


@frappe.whitelist()
def get_employee_geo_fence_data(employee: str) -> dict:
    """Return the primary active Geo Fence for an employee (for map display)."""
    from geo_attendance.api.geo_utils import get_employee_geo_fences

    fences = get_employee_geo_fences(employee)
    return {"fences": fences}


@frappe.whitelist()
def checkin_with_geo(
    employee: str,
    log_type: str,
    latitude: float,
    longitude: float,
    accuracy: float = 0,
    device_id: Optional[str] = None,
    browser: Optional[str] = None,
) -> dict:
    """
    Create an Employee Checkin record with geo-validation.
    Returns the created checkin name or raises on failure.
    """
    frappe.only_for(
        ["Geo Attendance Manager", "Geo Attendance User", "HR Manager", "Employee"]
    )

    doc = frappe.new_doc("Employee Checkin")
    doc.employee = employee
    doc.log_type = log_type
    doc.time = now_datetime()
    doc.latitude = float(latitude)
    doc.longitude = float(longitude)
    doc.gps_accuracy = float(accuracy)
    doc.device_id = device_id
    doc.browser = browser
    # validate_geo_checkin fires before_insert automatically

    doc.insert(ignore_permissions=False)
    frappe.db.commit()

    return {
        "checkin": doc.name,
        "status": doc.geo_validation_status,
        "message": doc.geo_validation_message,
        "distance": doc.distance_from_fence,
    }


@frappe.whitelist()
def get_attendance_status(employee: str, date: Optional[str] = None) -> dict:
    """Return today's check-in status for an employee."""
    date = date or nowdate()
    checkins = frappe.get_all(
        "Employee Checkin",
        filters={
            "employee": employee,
            "time": ["between", [f"{date} 00:00:00", f"{date} 23:59:59"]],
        },
        fields=[
            "name",
            "log_type",
            "time",
            "geo_validation_status",
            "distance_from_fence",
        ],
        order_by="time asc",
    )
    return {"date": date, "checkins": checkins}


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _apply_bypass(doc, reason: str):
    doc.geo_validation_status = "Bypassed"
    doc.geo_validation_message = reason


def _capture_device_info(doc):
    """Populate device/network fields from the current HTTP request."""
    try:
        request = frappe.local.request
        if request:
            doc.ip_address = request.remote_addr
            doc.browser = request.user_agent.browser if request.user_agent else None
    except Exception:
        pass
