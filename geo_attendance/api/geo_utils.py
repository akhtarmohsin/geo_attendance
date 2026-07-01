"""
Geo-spatial utility functions for the Geo Attendance application.
All calculations are pure Python with no external spatial libraries required.
"""

import math
from typing import Optional

import frappe
from frappe.utils import nowdate


EARTH_RADIUS_METERS = 6_371_000  # mean Earth radius


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate the great-circle distance between two points on Earth using the
    Haversine formula.

    Args:
        lat1, lon1: Coordinates of point 1 (decimal degrees).
        lat2, lon2: Coordinates of point 2 (decimal degrees).

    Returns:
        Distance in metres.
    """
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)

    a = (
        math.sin(dphi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return EARTH_RADIUS_METERS * c


def get_settings() -> "frappe.Document":
    """Return cached Geo Attendance Settings singleton."""
    cache_key = "geo_attendance_settings"
    settings = frappe.cache().get_value(cache_key)
    if not settings:
        settings = frappe.get_cached_doc("Geo Attendance Settings")
        frappe.cache().set_value(cache_key, settings, expires_in_sec=300)
    return settings


def get_employee_geo_fences(employee: str, date: Optional[str] = None) -> list[dict]:
    """
    Return all active Geo Fences assigned to an employee on *date* (today if None).
    Sorted by priority ascending (lower = higher priority).
    """
    date = date or nowdate()
    cache_key = f"employee_geo_assignments_{employee}_{date}"
    cached = frappe.cache().get_value(cache_key)
    if cached is not None:
        return cached

    assignments = frappe.get_all(
        "Employee Geo Assignment",
        filters={
            "employee": employee,
            "active": 1,
            "effective_from": ["<=", date],
            "effective_to": ["in", ["", None, [">=", date]]],
        },
        fields=["geo_fence", "priority"],
        order_by="priority asc",
        ignore_permissions=True,
    )

    # Fetch fence details for each assignment
    fences = []
    for a in assignments:
        fence = frappe.db.get_value(
            "Geo Fence",
            {"name": a.geo_fence, "active": 1},
            ["name", "latitude", "longitude", "radius", "accuracy_threshold"],
            as_dict=True,
        )
        if fence:
            fence["priority"] = a.priority
            fences.append(fence)

    frappe.cache().set_value(cache_key, fences, expires_in_sec=300)
    return fences


def validate_location_against_fences(
    employee: str,
    latitude: float,
    longitude: float,
    accuracy: float,
    date: Optional[str] = None,
) -> dict:
    """
    Validate an employee's GPS location against their assigned Geo Fences.

    Returns a dict with:
        status (str): 'Success' | 'Failed' | 'Error' | 'Bypassed'
        message (str): Human-readable explanation.
        geo_fence (str | None): Name of matched fence (if any).
        distance (float | None): Distance from fence centre in metres.
    """
    settings = get_settings()

    if not settings.enable_geo_attendance:
        return _bypass("Geo Attendance is disabled globally.")

    # GPS accuracy check
    threshold = settings.gps_accuracy_threshold or 100
    if accuracy and accuracy > threshold:
        return _failure(
            f"GPS accuracy ({accuracy:.0f} m) is worse than the allowed threshold ({threshold} m). "
            "Please move to an open area and try again.",
            None,
            None,
        )

    fences = get_employee_geo_fences(employee, date)
    if not fences:
        return _failure(
            "No active Geo Fence is assigned to this employee for today.",
            None,
            None,
        )

    # Try each fence by priority; succeed on first hit
    closest_fence = None
    closest_distance = float("inf")

    for fence in fences:
        distance = haversine_distance(
            latitude, longitude, fence["latitude"], fence["longitude"]
        )
        if distance < closest_distance:
            closest_distance = distance
            closest_fence = fence

        if distance <= fence["radius"]:
            return {
                "status": "Success",
                "message": f"Check-in accepted. You are {distance:.0f} m from {fence['name']}.",
                "geo_fence": fence["name"],
                "distance": round(distance, 2),
            }

    # Employee is outside all fences
    return _failure(
        f"You are {closest_distance:.0f} m from the nearest geo-fence ({closest_fence['name']}), "
        f"which only allows check-in within {closest_fence['radius']} m.",
        closest_fence["name"] if closest_fence else None,
        round(closest_distance, 2),
    )


def is_remote_work_day(employee: str, date: Optional[str] = None) -> tuple[bool, str]:
    """
    Check whether the employee has an approved remote-work arrangement for *date*.
    Returns (bypass: bool, reason: str).
    """
    date = date or nowdate()
    settings = get_settings()

    # WFH bypass
    if settings.allow_wfh_bypass:
        wfh = frappe.db.exists(
            "Leave Application",
            {
                "employee": employee,
                "leave_type": "Work From Home",
                "from_date": ["<=", date],
                "to_date": [">=", date],
                "status": "Approved",
                "docstatus": 1,
            },
        )
        if wfh:
            return True, "Approved Work From Home leave on this day."

    # On Duty bypass
    if settings.allow_on_duty_bypass:
        on_duty = frappe.db.exists(
            "Attendance Request",
            {
                "employee": employee,
                "reason": "On Duty",
                "from_date": ["<=", date],
                "to_date": [">=", date],
                "docstatus": 1,
            },
        )
        if on_duty:
            return True, "Approved On Duty request on this day."

    # Field employee bypass
    if settings.allow_field_employee_bypass:
        emp_type = frappe.db.get_value("Employee", employee, "employment_type")
        if emp_type and "field" in emp_type.lower():
            return True, "Employee is classified as a Field Employee."

    return False, ""


def is_holiday_or_off(employee: str, date: Optional[str] = None) -> tuple[bool, str]:
    """Return (True, reason) if *date* is a holiday or weekly off for employee."""
    date = date or nowdate()
    settings = get_settings()

    if not (settings.ignore_on_holidays or settings.ignore_on_weekly_off):
        return False, ""

    holiday_list = frappe.db.get_value("Employee", employee, "holiday_list")
    if not holiday_list:
        return False, ""

    holiday = frappe.db.get_value(
        "Holiday",
        {"parent": holiday_list, "holiday_date": date},
        ["holiday_date", "weekly_off"],
        as_dict=True,
    )
    if not holiday:
        return False, ""

    if holiday.weekly_off and settings.ignore_on_weekly_off:
        return True, "Weekly off — geo-fence validation skipped."
    if not holiday.weekly_off and settings.ignore_on_holidays:
        return True, "Public holiday — geo-fence validation skipped."

    return False, ""


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _bypass(message: str) -> dict:
    return {
        "status": "Bypassed",
        "message": message,
        "geo_fence": None,
        "distance": None,
    }


def _failure(message: str, geo_fence, distance) -> dict:
    return {
        "status": "Failed",
        "message": message,
        "geo_fence": geo_fence,
        "distance": distance,
    }
