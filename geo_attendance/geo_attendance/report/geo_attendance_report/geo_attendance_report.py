"""Geo Attendance Report — full check-in log with geo-validation details."""

import frappe
from frappe import _


def execute(filters=None):
    filters = filters or {}
    columns = get_columns()
    data = get_data(filters)
    return columns, data


def get_columns():
    return [
        {"label": _("Date"), "fieldname": "date", "fieldtype": "Date", "width": 100},
        {
            "label": _("Employee"),
            "fieldname": "employee",
            "fieldtype": "Link",
            "options": "Employee",
            "width": 130,
        },
        {
            "label": _("Employee Name"),
            "fieldname": "employee_name",
            "fieldtype": "Data",
            "width": 150,
        },
        {
            "label": _("Log Type"),
            "fieldname": "log_type",
            "fieldtype": "Data",
            "width": 80,
        },
        {
            "label": _("Time"),
            "fieldname": "time",
            "fieldtype": "Datetime",
            "width": 150,
        },
        {
            "label": _("Geo Fence"),
            "fieldname": "geo_fence",
            "fieldtype": "Link",
            "options": "Geo Fence",
            "width": 150,
        },
        {
            "label": _("Distance (m)"),
            "fieldname": "distance_from_fence",
            "fieldtype": "Float",
            "width": 110,
        },
        {
            "label": _("Validation Status"),
            "fieldname": "geo_validation_status",
            "fieldtype": "Data",
            "width": 130,
        },
        {
            "label": _("GPS Accuracy (m)"),
            "fieldname": "gps_accuracy",
            "fieldtype": "Float",
            "width": 120,
        },
        {
            "label": _("Latitude"),
            "fieldname": "latitude",
            "fieldtype": "Float",
            "width": 110,
        },
        {
            "label": _("Longitude"),
            "fieldname": "longitude",
            "fieldtype": "Float",
            "width": 110,
        },
        {
            "label": _("Branch"),
            "fieldname": "branch",
            "fieldtype": "Link",
            "options": "Branch",
            "width": 120,
        },
        {
            "label": _("Department"),
            "fieldname": "department",
            "fieldtype": "Link",
            "options": "Department",
            "width": 130,
        },
        {
            "label": _("Message"),
            "fieldname": "geo_validation_message",
            "fieldtype": "Data",
            "width": 200,
        },
    ]


def get_data(filters):
    conditions = []
    values = {}

    if filters.get("company"):
        conditions.append("emp.company = %(company)s")
        values["company"] = filters["company"]
    if filters.get("branch"):
        conditions.append("emp.branch = %(branch)s")
        values["branch"] = filters["branch"]
    if filters.get("department"):
        conditions.append("emp.department = %(department)s")
        values["department"] = filters["department"]
    if filters.get("employee"):
        conditions.append("ec.employee = %(employee)s")
        values["employee"] = filters["employee"]
    if filters.get("from_date"):
        conditions.append("DATE(ec.time) >= %(from_date)s")
        values["from_date"] = filters["from_date"]
    if filters.get("to_date"):
        conditions.append("DATE(ec.time) <= %(to_date)s")
        values["to_date"] = filters["to_date"]
    if filters.get("geo_fence"):
        conditions.append("ec.geo_fence = %(geo_fence)s")
        values["geo_fence"] = filters["geo_fence"]
    if filters.get("validation_status"):
        conditions.append("ec.geo_validation_status = %(validation_status)s")
        values["validation_status"] = filters["validation_status"]

    where = ("WHERE " + " AND ".join(conditions)) if conditions else ""

    return frappe.db.sql(
        f"""
        SELECT
            DATE(ec.time)              AS date,
            ec.employee,
            ec.employee_name,
            ec.log_type,
            ec.time,
            ec.geo_fence,
            ec.distance_from_fence,
            ec.geo_validation_status,
            ec.gps_accuracy,
            ec.latitude,
            ec.longitude,
            emp.branch,
            emp.department,
            ec.geo_validation_message
        FROM `tabEmployee Checkin` ec
        LEFT JOIN `tabEmployee` emp ON emp.name = ec.employee
        {where}
        ORDER BY ec.time DESC
        LIMIT 5000
        """,
        values,
        as_dict=True,
    )


def get_filters():
    return [
        {
            "fieldname": "company",
            "label": _("Company"),
            "fieldtype": "Link",
            "options": "Company",
        },
        {
            "fieldname": "branch",
            "label": _("Branch"),
            "fieldtype": "Link",
            "options": "Branch",
        },
        {
            "fieldname": "department",
            "label": _("Department"),
            "fieldtype": "Link",
            "options": "Department",
        },
        {
            "fieldname": "employee",
            "label": _("Employee"),
            "fieldtype": "Link",
            "options": "Employee",
        },
        {
            "fieldname": "from_date",
            "label": _("From Date"),
            "fieldtype": "Date",
            "default": frappe.utils.add_months(frappe.utils.nowdate(), -1),
        },
        {
            "fieldname": "to_date",
            "label": _("To Date"),
            "fieldtype": "Date",
            "default": frappe.utils.nowdate(),
        },
        {
            "fieldname": "geo_fence",
            "label": _("Geo Fence"),
            "fieldtype": "Link",
            "options": "Geo Fence",
        },
        {
            "fieldname": "validation_status",
            "label": _("Validation Status"),
            "fieldtype": "Select",
            "options": "\nSuccess\nFailed\nBypassed\nError",
        },
    ]
