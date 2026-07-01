"""REST APIs for the Geo Attendance admin dashboard."""

from typing import Optional

import frappe
from frappe.utils import nowdate


@frappe.whitelist()
def get_dashboard_data(date: str | None = None) -> dict:
    """Return aggregated stats for the admin dashboard."""
    frappe.only_for(["Geo Attendance Manager", "HR Manager", "System Manager"])
    date = date or nowdate()

    total_checkins = frappe.db.count(
        "Employee Checkin",
        {"time": ["between", [f"{date} 00:00:00", f"{date} 23:59:59"]]},
    )

    logs = frappe.get_all(
        "Geo Attendance Log",
        filters={"timestamp": ["between", [f"{date} 00:00:00", f"{date} 23:59:59"]]},
        fields=[
            "validation_status",
            "employee",
            "geo_fence",
            "distance_from_fence",
            "accuracy",
        ],
    )

    success = sum(1 for log in logs if log.validation_status == "Success")
    failed = sum(1 for log in logs if log.validation_status == "Failed")
    bypassed = sum(1 for log in logs if log.validation_status == "Bypassed")

    # Fence utilisation
    fence_usage: dict[str, int] = {}
    for log in logs:
        if log.geo_fence:
            fence_usage[log.geo_fence] = fence_usage.get(log.geo_fence, 0) + 1

    # Outside fences
    outside = frappe.get_all(
        "Geo Attendance Log",
        filters={
            "timestamp": ["between", [f"{date} 00:00:00", f"{date} 23:59:59"]],
            "validation_status": "Failed",
        },
        fields=["employee", "distance_from_fence", "geo_fence"],
    )

    # GPS accuracy distribution buckets
    accuracy_dist = {"<10": 0, "10-25": 0, "25-50": 0, "50-100": 0, ">100": 0}
    for log in logs:
        acc = log.accuracy or 0
        if acc < 10:
            accuracy_dist["<10"] += 1
        elif acc < 25:
            accuracy_dist["10-25"] += 1
        elif acc < 50:
            accuracy_dist["25-50"] += 1
        elif acc <= 100:
            accuracy_dist["50-100"] += 1
        else:
            accuracy_dist[">100"] += 1

    return {
        "date": date,
        "total_checkins": total_checkins,
        "success": success,
        "failed": failed,
        "bypassed": bypassed,
        "outside_fence": outside,
        "fence_usage": fence_usage,
        "accuracy_distribution": accuracy_dist,
    }


@frappe.whitelist()
def get_live_checkin_map(date: str | None = None) -> list:
    """Return today's check-ins with coordinates for live map display."""
    frappe.only_for(["Geo Attendance Manager", "HR Manager", "System Manager"])
    date = date or nowdate()

    return frappe.get_all(
        "Geo Attendance Log",
        filters={"timestamp": ["between", [f"{date} 00:00:00", f"{date} 23:59:59"]]},
        fields=[
            "employee",
            "employee_name",
            "latitude",
            "longitude",
            "validation_status",
            "geo_fence",
            "distance_from_fence",
            "timestamp",
        ],
        order_by="timestamp desc",
        limit=500,
    )
