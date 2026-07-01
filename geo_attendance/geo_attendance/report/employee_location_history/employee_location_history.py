"""Employee Location History — full GPS trace per employee."""

import frappe
from frappe import _


def execute(filters=None):
    filters = filters or {}
    columns = get_columns()
    data = get_data(filters)
    return columns, data


def get_columns():
    return [
        {
            "label": _("Timestamp"),
            "fieldname": "timestamp",
            "fieldtype": "Datetime",
            "width": 150,
        },
        {
            "label": _("Employee"),
            "fieldname": "employee",
            "fieldtype": "Link",
            "options": "Employee",
            "width": 120,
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
            "label": _("GPS Accuracy (m)"),
            "fieldname": "accuracy",
            "fieldtype": "Float",
            "width": 120,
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
            "label": _("Status"),
            "fieldname": "validation_status",
            "fieldtype": "Data",
            "width": 100,
        },
        {
            "label": _("Device"),
            "fieldname": "device_type",
            "fieldtype": "Data",
            "width": 100,
        },
    ]


def get_data(filters):
    conditions = []
    values = {}

    if filters.get("employee"):
        conditions.append("employee = %(employee)s")
        values["employee"] = filters["employee"]
    if filters.get("from_date"):
        conditions.append("DATE(timestamp) >= %(from_date)s")
        values["from_date"] = filters["from_date"]
    if filters.get("to_date"):
        conditions.append("DATE(timestamp) <= %(to_date)s")
        values["to_date"] = filters["to_date"]

    where = ("WHERE " + " AND ".join(conditions)) if conditions else ""

    return frappe.db.sql(
        f"""
        SELECT timestamp, employee, employee_name, log_type, latitude, longitude,
               accuracy, geo_fence, distance_from_fence, validation_status, device_type
        FROM `tabGeo Attendance Log`
        {where}
        ORDER BY employee, timestamp
        LIMIT 10000
        """,
        values,
        as_dict=True,
    )
