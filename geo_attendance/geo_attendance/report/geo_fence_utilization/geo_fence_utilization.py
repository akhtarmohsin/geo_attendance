"""Geo Fence Utilization Report — usage stats per fence."""

import frappe
from frappe import _


def execute(filters=None):
    filters = filters or {}
    return get_columns(), get_data(filters)


def get_columns():
    return [
        {
            "label": _("Geo Fence"),
            "fieldname": "geo_fence",
            "fieldtype": "Link",
            "options": "Geo Fence",
            "width": 180,
        },
        {
            "label": _("Company"),
            "fieldname": "company",
            "fieldtype": "Link",
            "options": "Company",
            "width": 130,
        },
        {
            "label": _("Branch"),
            "fieldname": "branch",
            "fieldtype": "Link",
            "options": "Branch",
            "width": 120,
        },
        {
            "label": _("Total Check-ins"),
            "fieldname": "total",
            "fieldtype": "Int",
            "width": 120,
        },
        {
            "label": _("Unique Employees"),
            "fieldname": "unique_employees",
            "fieldtype": "Int",
            "width": 140,
        },
        {
            "label": _("Success"),
            "fieldname": "success",
            "fieldtype": "Int",
            "width": 90,
        },
        {"label": _("Failed"), "fieldname": "failed", "fieldtype": "Int", "width": 90},
        {
            "label": _("Avg Distance (m)"),
            "fieldname": "avg_distance",
            "fieldtype": "Float",
            "width": 130,
        },
    ]


def get_data(filters):
    conditions = []
    values = {}

    if filters.get("from_date"):
        conditions.append("DATE(l.timestamp) >= %(from_date)s")
        values["from_date"] = filters["from_date"]
    if filters.get("to_date"):
        conditions.append("DATE(l.timestamp) <= %(to_date)s")
        values["to_date"] = filters["to_date"]
    if filters.get("company"):
        conditions.append("gf.company = %(company)s")
        values["company"] = filters["company"]

    where = ("WHERE " + " AND ".join(conditions)) if conditions else ""

    return frappe.db.sql(
        f"""
        SELECT
            l.geo_fence, gf.company, gf.branch,
            COUNT(*)                     AS total,
            COUNT(DISTINCT l.employee)   AS unique_employees,
            SUM(l.validation_status = 'Success') AS success,
            SUM(l.validation_status = 'Failed')  AS failed,
            AVG(l.distance_from_fence)           AS avg_distance
        FROM `tabGeo Attendance Log` l
        LEFT JOIN `tabGeo Fence` gf ON gf.name = l.geo_fence
        {where}
        GROUP BY l.geo_fence
        ORDER BY total DESC
        """,
        values,
        as_dict=True,
    )
