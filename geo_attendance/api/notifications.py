"""Email and system notification helpers."""

import frappe
from frappe import _
from frappe.utils import now_datetime


def send_failed_checkin_alert(checkin_doc: dict, log_name: str):
    """Send an email alert when an employee's check-in fails geo-validation."""
    settings = frappe.get_cached_doc("Geo Attendance Settings")
    if not settings.enable_email_alerts:
        return

    recipients = [
        r.strip()
        for r in (settings.email_alert_recipients or "").split(",")
        if r.strip()
    ]
    if not recipients:
        return

    employee = checkin_doc.get("employee")
    employee_name = checkin_doc.get("employee_name") or employee
    message = checkin_doc.get("geo_validation_message", "Unknown reason")
    distance = checkin_doc.get("distance_from_fence")

    body = f"""
    <h3>Geo-Fence Check-in Failed</h3>
    <p><b>Employee:</b> {employee_name} ({employee})</p>
    <p><b>Reason:</b> {message}</p>
    <p><b>Distance from Fence:</b> {distance or "N/A"} m</p>
    <p><b>Time:</b> {now_datetime()}</p>
    <p><b>Audit Log:</b> {log_name}</p>
    """

    frappe.sendmail(
        recipients=recipients,
        subject=_("Geo-Fence Check-in Failed — {0}").format(employee_name),
        message=body,
        delayed=False,
    )

    # System notification for HR users
    frappe.publish_realtime(
        event="geo_checkin_failed",
        message={
            "employee": employee,
            "employee_name": employee_name,
            "message": message,
        },
        user="Administrator",
    )


def send_daily_attendance_summary():
    """Scheduled daily task — send attendance summary email."""
    settings = frappe.get_cached_doc("Geo Attendance Settings")
    if not settings.enable_email_alerts:
        return

    recipients = [
        r.strip()
        for r in (settings.email_alert_recipients or "").split(",")
        if r.strip()
    ]
    if not recipients:
        return

    from frappe.utils import nowdate

    date = nowdate()
    total = frappe.db.count("Employee Checkin", {"time": ["like", f"{date}%"]})
    failed = frappe.db.count(
        "Geo Attendance Log",
        {"timestamp": ["like", f"{date}%"], "validation_status": "Failed"},
    )

    frappe.sendmail(
        recipients=recipients,
        subject=_("Daily Geo Attendance Summary — {0}").format(date),
        message=f"""
        <h3>Daily Geo Attendance Summary</h3>
        <p><b>Date:</b> {date}</p>
        <p><b>Total Check-ins:</b> {total}</p>
        <p><b>Failed Validations:</b> {failed}</p>
        """,
        delayed=False,
    )
