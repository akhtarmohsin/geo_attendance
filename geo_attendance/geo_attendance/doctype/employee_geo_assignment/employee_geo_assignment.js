frappe.ui.form.on("Employee Geo Assignment", {
	employee(frm) {
		if (frm.doc.employee) {
			frappe.db.get_value("Employee", frm.doc.employee, ["company", "branch", "department"])
				.then(r => {
					const v = r.message;
					if (v) {
						frm.set_value("company", v.company);
						frm.set_value("branch", v.branch);
						frm.set_value("department", v.department);
					}
				});
		}
	},
});
