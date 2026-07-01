"""Branch Attendance Report — aggregated attendance by branch."""

import frappe
from frappe import _


def execute(filters=None):
    filters = filters or {}
    return get_columns(), get_data(filters)


def get_columns():
    return [
        {
            "label": _("Branch"),
            "fieldname": "branch",
            "fieldtype": "Link",
            "options": "Branch",
            "width": 150,
        },
        {
            "label": _("Company"),
            "fieldname": "company",
            "fieldtype": "Link",
            "options": "Company",
            "width": 130,
        },
        {"label": _("Date"), "fieldname": "date", "fieldtype": "Date", "width": 100},
        {
            "label": _("Total Check-ins"),
            "fieldname": "total",
            "fieldtype": "Int",
            "width": 120,
        },
        {
            "label": _("Success"),
            "fieldname": "success",
            "fieldtype": "Int",
            "width": 90,
        },
        {"label": _("Failed"), "fieldname": "failed", "fieldtype": "Int", "width": 90},
        {
            "label": _("Unique Employees"),
            "fieldname": "unique_emp",
            "fieldtype": "Int",
            "width": 140,
        },
    ]


def get_data(filters):
    conditions = ["emp.branch IS NOT NULL"]
    values = {}

    if filters.get("company"):
        conditions.append("emp.company = %(company)s")
        values["company"] = filters["company"]
    if filters.get("branch"):
        conditions.append("emp.branch = %(branch)s")
        values["branch"] = filters["branch"]
    if filters.get("from_date"):
        conditions.append("DATE(l.timestamp) >= %(from_date)s")
        values["from_date"] = filters["from_date"]
    if filters.get("to_date"):
        conditions.append("DATE(l.timestamp) <= %(to_date)s")
        values["to_date"] = filters["to_date"]

    where = "WHERE " + " AND ".join(conditions)

    return frappe.db.sql(
        f"""
        SELECT
            emp.branch, emp.company,
            DATE(l.timestamp) AS date,
            COUNT(*) AS total,
            SUM(l.validation_status = 'Success') AS success,
            SUM(l.validation_status = 'Failed')  AS failed,
            COUNT(DISTINCT l.employee)            AS unique_emp
        FROM `tabGeo Attendance Log` l
        JOIN `tabEmployee` emp ON emp.name = l.employee
        {where}
        GROUP BY emp.branch, DATE(l.timestamp)
        ORDER BY date DESC, branch
        """,
        values,
        as_dict=True,
    )
