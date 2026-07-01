"""Failed Geo Attendance Validation Report."""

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
            "label": _("Fence Radius (m)"),
            "fieldname": "fence_radius",
            "fieldtype": "Int",
            "width": 110,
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
            "label": _("Device"),
            "fieldname": "device_type",
            "fieldtype": "Data",
            "width": 100,
        },
        {
            "label": _("Browser"),
            "fieldname": "browser",
            "fieldtype": "Data",
            "width": 120,
        },
        {
            "label": _("IP Address"),
            "fieldname": "ip_address",
            "fieldtype": "Data",
            "width": 120,
        },
        {
            "label": _("Reason"),
            "fieldname": "validation_message",
            "fieldtype": "Data",
            "width": 250,
        },
    ]


def get_data(filters):
    conditions = ["l.validation_status = 'Failed'"]
    values = {}

    if filters.get("employee"):
        conditions.append("l.employee = %(employee)s")
        values["employee"] = filters["employee"]
    if filters.get("from_date"):
        conditions.append("DATE(l.timestamp) >= %(from_date)s")
        values["from_date"] = filters["from_date"]
    if filters.get("to_date"):
        conditions.append("DATE(l.timestamp) <= %(to_date)s")
        values["to_date"] = filters["to_date"]
    if filters.get("geo_fence"):
        conditions.append("l.geo_fence = %(geo_fence)s")
        values["geo_fence"] = filters["geo_fence"]

    where = "WHERE " + " AND ".join(conditions)

    return frappe.db.sql(
        f"""
        SELECT
            l.timestamp, l.employee, l.employee_name, l.geo_fence,
            l.distance_from_fence, l.fence_radius, l.latitude, l.longitude,
            l.accuracy, l.device_type, l.browser, l.ip_address, l.validation_message
        FROM `tabGeo Attendance Log` l
        {where}
        ORDER BY l.timestamp DESC
        LIMIT 5000
        """,
        values,
        as_dict=True,
    )
