"""Employee Geo Assignment DocType controller."""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate


class EmployeeGeoAssignment(Document):
    """Maps an employee to one or more Geo Fences with a validity period."""

    def validate(self):
        self._validate_dates()
        self._validate_geo_fence_active()
        self._fetch_employee_details()

    def _validate_dates(self):
        if self.effective_to and getdate(self.effective_from) > getdate(
            self.effective_to
        ):
            frappe.throw(_("Effective From cannot be after Effective To."))

    def _validate_geo_fence_active(self):
        fence = frappe.db.get_value("Geo Fence", self.geo_fence, "active")
        if not fence:
            frappe.throw(
                _(
                    "Geo Fence {0} is not active. Please activate it before assigning."
                ).format(self.geo_fence)
            )

    def _fetch_employee_details(self):
        emp = frappe.db.get_value(
            "Employee",
            self.employee,
            ["company", "branch", "department"],
            as_dict=True,
        )
        if emp:
            if not self.company:
                self.company = emp.company
            if not self.branch:
                self.branch = emp.branch
            if not self.department:
                self.department = emp.department

    def on_update(self):
        frappe.cache().delete_key(f"employee_geo_assignments_{self.employee}")
