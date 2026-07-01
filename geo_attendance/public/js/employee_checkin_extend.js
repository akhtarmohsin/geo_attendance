/**
 * employee_checkin_extend.js
 * Extends the Employee Checkin DocType form with geo-location capture,
 * map preview, and validation feedback.
 *
 * Loaded via hooks.py doctype_js without modifying core HRMS code.
 */

frappe.ui.form.on("Employee Checkin", {
	refresh(frm) {
		if (frm.is_new()) {
			frm.add_custom_button(__("Capture GPS & Check In"), () => {
				geo_attendance_checkin_flow(frm);
			}, __("Geo Attendance"));
		}

		// Render map if coords already saved
		if (frm.doc.latitude && frm.doc.longitude) {
			frm.trigger("render_checkin_map");
		}

		// Colour-code the validation status badge
		if (frm.doc.geo_validation_status) {
			const colour = {
				Success: "green",
				Failed: "red",
				Bypassed: "yellow",
				Error: "orange",
			}[frm.doc.geo_validation_status] || "grey";
			frm.set_intro(
				`${__("Geo Validation")}: <b>${frm.doc.geo_validation_status}</b> — ${frm.doc.geo_validation_message || ""}`,
				colour
			);
		}
	},

	render_checkin_map(frm) {
		// If map container exists in the form (added via custom HTML field), render it
		const container = frm.fields_dict.geo_section2
			? frm.fields_dict.geo_section2.$wrapper.find(".geo-checkin-map")[0]
			: null;
		if (!container) return;

		const inside = frm.doc.geo_validation_status === "Success";
		frappe.call({
			method: "geo_attendance.api.checkin.get_employee_geo_fence_data",
			args: { employee: frm.doc.employee },
			callback(r) {
				const fences = r.message?.fences || [];
				if (!fences.length) return;
				const primary = fences[0];
				geo_attendance.render_map(container, {
					lat: primary.latitude,
					lng: primary.longitude,
					radius: primary.radius,
					emp_lat: frm.doc.latitude,
					emp_lng: frm.doc.longitude,
					inside,
					distance: frm.doc.distance_from_fence,
				});
			},
		});
	},
});

/* ── GPS check-in flow ─────────────────────────────────────────────────── */

async function geo_attendance_checkin_flow(frm) {
	if (!frm.doc.employee) {
		frappe.msgprint({ message: __("Please select an employee first."), indicator: "orange" });
		return;
	}

	const indicator = frappe.show_progress(__("Capturing GPS…"), 0, 100, __("Please wait"));

	let gps;
	try {
		gps = await geo_attendance.get_current_position({ retries: 3, timeout: 15000 });
	} catch (err) {
		frappe.hide_progress();
		frappe.msgprint({ message: err, indicator: "red", title: __("GPS Error") });
		return;
	}

	frappe.show_progress(__("Validating location…"), 50, 100);

	// Pre-validate on the server
	let validation;
	try {
		const res = await frappe.call({
			method: "geo_attendance.api.checkin.validate_attendance",
			args: {
				employee: frm.doc.employee,
				latitude: gps.latitude,
				longitude: gps.longitude,
				accuracy: gps.accuracy,
			},
		});
		validation = res.message;
	} catch (e) {
		frappe.hide_progress();
		frappe.msgprint({ message: __("Server validation error. Please try again."), indicator: "red" });
		return;
	}

	frappe.hide_progress();

	frm._geo_distance = validation.distance;
	frm._geo_validation_inside = validation.status === "Success" || validation.status === "Bypassed";

	// Fetch fences for map preview
	const fenceRes = await frappe.call({
		method: "geo_attendance.api.checkin.get_employee_geo_fence_data",
		args: { employee: frm.doc.employee },
	});
	frm._geo_fences = fenceRes.message?.fences || [];

	// Show confirmation dialog with map
	const statusIcon = frm._geo_validation_inside ? "✅" : "❌";
	const statusColour = frm._geo_validation_inside ? "#27ae60" : "#e74c3c";

	const dialog = new frappe.ui.Dialog({
		title: __("Geo Attendance — Check-In Confirmation"),
		fields: [
			{
				fieldname: "status_html",
				fieldtype: "HTML",
				options: `<div style="padding:10px 0;color:${statusColour};font-weight:600;font-size:14px;">
					${statusIcon} ${validation.message}
				</div>`,
			},
			{
				fieldname: "map_preview",
				fieldtype: "HTML",
				options: `<div id="ga-flow-map" style="height:320px;width:100%;border-radius:6px;"></div>`,
			},
			{
				fieldname: "accuracy_note",
				fieldtype: "HTML",
				options: `<p style="font-size:12px;color:#888;margin-top:6px;">
					GPS Accuracy: ${gps.accuracy.toFixed(0)} m &nbsp;|&nbsp;
					${validation.distance != null ? "Distance from fence: " + validation.distance.toFixed(0) + " m" : ""}
				</p>`,
			},
		],
		primary_action_label: frm._geo_validation_inside ? __("Confirm Check-In") : __("Check In Anyway (Admin)"),
		secondary_action_label: __("Cancel"),
		primary_action() {
			dialog.hide();
			frm.set_value("latitude", gps.latitude);
			frm.set_value("longitude", gps.longitude);
			frm.set_value("gps_accuracy", gps.accuracy);
			frm.set_value("geo_validation_status", validation.status);
			frm.set_value("geo_validation_message", validation.message);
			if (validation.geo_fence) frm.set_value("geo_fence", validation.geo_fence);
			if (validation.distance != null) frm.set_value("distance_from_fence", validation.distance);

			// Block non-managers from submitting failed validations
			if (validation.status === "Failed" && !frappe.user.has_role("Geo Attendance Manager")) {
				frappe.msgprint({
					message: __("Check-in rejected: you are outside the allowed geo-fence."),
					indicator: "red",
					title: __("Access Denied"),
				});
				return;
			}
			frm.save();
		},
	});

	dialog.show();

	setTimeout(() => {
		const primary = frm._geo_fences[0];
		if (primary) {
			geo_attendance.render_map("#ga-flow-map", {
				lat: primary.latitude,
				lng: primary.longitude,
				radius: primary.radius,
				emp_lat: gps.latitude,
				emp_lng: gps.longitude,
				inside: frm._geo_validation_inside,
				distance: validation.distance,
			});
		}
	}, 200);
}
