"""
Patch v1.0 — Add geo custom fields to Employee Checkin.
Idempotent; safe to re-run.
"""

import frappe


def execute():
    from geo_attendance.setup.install import _create_custom_fields

    _create_custom_fields()
    frappe.db.commit()
