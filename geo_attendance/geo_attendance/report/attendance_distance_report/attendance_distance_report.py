"""Attendance Distance Report — average/max distance per employee/fence."""

import frappe
from frappe import _


def execute(filters=None):
    filters = filters or {}
    return get_columns(), get_data(filters)


def get_columns():
    return [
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
            "label": _("Geo Fence"),
            "fieldname": "geo_fence",
            "fieldtype": "Link",
            "options": "Geo Fence",
            "width": 150,
        },
        {
            "label": _("Check-ins"),
            "fieldname": "total",
            "fieldtype": "Int",
            "width": 90,
        },
        {
            "label": _("Avg Distance (m)"),
            "fieldname": "avg_distance",
            "fieldtype": "Float",
            "width": 130,
        },
        {
            "label": _("Max Distance (m)"),
            "fieldname": "max_distance",
            "fieldtype": "Float",
            "width": 130,
        },
        {
            "label": _("Min Distance (m)"),
            "fieldname": "min_distance",
            "fieldtype": "Float",
            "width": 130,
        },
        {
            "label": _("Success"),
            "fieldname": "success_count",
            "fieldtype": "Int",
            "width": 90,
        },
        {
            "label": _("Failed"),
            "fieldname": "failed_count",
            "fieldtype": "Int",
            "width": 90,
        },
    ]


def get_data(filters):
    conditions = []
    values = {}

    if filters.get("from_date"):
        conditions.append("DATE(timestamp) >= %(from_date)s")
        values["from_date"] = filters["from_date"]
    if filters.get("to_date"):
        conditions.append("DATE(timestamp) <= %(to_date)s")
        values["to_date"] = filters["to_date"]
    if filters.get("employee"):
        conditions.append("employee = %(employee)s")
        values["employee"] = filters["employee"]
    if filters.get("geo_fence"):
        conditions.append("geo_fence = %(geo_fence)s")
        values["geo_fence"] = filters["geo_fence"]

    where = ("WHERE " + " AND ".join(conditions)) if conditions else ""

    return frappe.db.sql(
        f"""
        SELECT
            employee, employee_name, geo_fence,
            COUNT(*) AS total,
            AVG(distance_from_fence) AS avg_distance,
            MAX(distance_from_fence) AS max_distance,
            MIN(distance_from_fence) AS min_distance,
            SUM(validation_status = 'Success') AS success_count,
            SUM(validation_status = 'Failed')  AS failed_count
        FROM `tabGeo Attendance Log`
        {where}
        GROUP BY employee, geo_fence
        ORDER BY employee
        """,
        values,
        as_dict=True,
    )
