/**
 * Geo Attendance Dashboard page controller.
 * Displays live stats, charts, and a map of today's check-ins.
 */

frappe.pages["geo-attendance-dashboard"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({
		parent: wrapper,
		title: __("Geo Attendance Dashboard"),
		single_column: true,
	});

	// Date picker
	const date_field = page.add_field({
		fieldtype: "Date",
		label: __("Date"),
		fieldname: "date",
		default: frappe.datetime.get_today(),
		change() {
			load_dashboard(page, date_field.get_value());
		},
	});

	page.add_button(__("Refresh"), () => load_dashboard(page, date_field.get_value()), {
		icon: "refresh",
	});

	// Initial render
	build_skeleton(page);
	load_dashboard(page, frappe.datetime.get_today());
};

function build_skeleton(page) {
	page.main.html(`
		<div class="container-fluid" id="geo-dash-root" style="padding:20px 0;">
			<!-- Summary cards -->
			<div class="row" id="geo-summary-row"></div>

			<!-- Accuracy distribution -->
			<div class="row" style="margin-top:20px;">
				<div class="col-md-6">
					<div class="geo-dashboard-card">
						<h5>${__("GPS Accuracy Distribution")}</h5>
						<div id="geo-accuracy-chart" style="height:220px;"></div>
					</div>
				</div>
				<div class="col-md-6">
					<div class="geo-dashboard-card">
						<h5>${__("Geo Fence Utilisation")}</h5>
						<div id="geo-fence-chart" style="height:220px;"></div>
					</div>
				</div>
			</div>

			<!-- Live map -->
			<div class="row" style="margin-top:20px;">
				<div class="col-12">
					<div class="geo-dashboard-card">
						<h5>${__("Live Map — Today's Check-ins")}</h5>
						<div id="geo-live-map" style="height:480px;"></div>
					</div>
				</div>
			</div>

			<!-- Outside-fence table -->
			<div class="row" style="margin-top:20px;">
				<div class="col-12">
					<div class="geo-dashboard-card">
						<h5>${__("Employees Outside Geo Fence")}</h5>
						<div id="geo-outside-table"></div>
					</div>
				</div>
			</div>
		</div>
	`);
}

function load_dashboard(page, date) {
	frappe.call({
		method: "geo_attendance.api.dashboard.get_dashboard_data",
		args: { date },
		callback(r) {
			if (!r.message) return;
			const data = r.message;
			render_summary_cards(data);
			render_accuracy_chart(data.accuracy_distribution);
			render_fence_chart(data.fence_usage);
			render_outside_table(data.outside_fence);
		},
	});

	// Load live map data
	frappe.call({
		method: "geo_attendance.api.dashboard.get_live_checkin_map",
		args: { date },
		callback(r) {
			if (r.message) render_live_map(r.message);
		},
	});
}

function render_summary_cards(data) {
	const cards = [
		{ label: __("Total Check-ins"), value: data.total_checkins, cls: "" },
		{ label: __("Successful"), value: data.success, cls: "geo-stat-success" },
		{ label: __("Failed"), value: data.failed, cls: "geo-stat-failed" },
		{ label: __("Bypassed"), value: data.bypassed, cls: "geo-stat-warning" },
	];

	const html = cards.map(c => `
		<div class="col-md-3 col-6">
			<div class="geo-dashboard-card ${c.cls}">
				<div class="stat-value">${c.value}</div>
				<div class="stat-label">${c.label}</div>
			</div>
		</div>
	`).join("");

	$("#geo-summary-row").html(html);
}

function render_accuracy_chart(dist) {
	const labels = Object.keys(dist);
	const values = Object.values(dist);

	if (window.Chart) {
		const ctx = document.createElement("canvas");
		document.getElementById("geo-accuracy-chart").innerHTML = "";
		document.getElementById("geo-accuracy-chart").appendChild(ctx);
		new Chart(ctx, {
			type: "bar",
			data: {
				labels,
				datasets: [{ label: __("Check-ins"), data: values, backgroundColor: "#4f81bd" }],
			},
			options: { responsive: true, maintainAspectRatio: false },
		});
	} else {
		// Fallback simple table
		const rows = labels.map((l, i) => `<tr><td>${l} m</td><td>${values[i]}</td></tr>`).join("");
		$("#geo-accuracy-chart").html(`<table class="table table-sm"><thead><tr><th>Accuracy</th><th>Count</th></tr></thead><tbody>${rows}</tbody></table>`);
	}
}

function render_fence_chart(usage) {
	const labels = Object.keys(usage);
	const values = Object.values(usage);

	const rows = labels.map((l, i) => `<tr><td>${l}</td><td>${values[i]}</td></tr>`).join("");
	$("#geo-fence-chart").html(
		labels.length
			? `<table class="table table-sm"><thead><tr><th>${__("Geo Fence")}</th><th>${__("Check-ins")}</th></tr></thead><tbody>${rows}</tbody></table>`
			: `<p class="text-muted">${__("No data for selected date.")}</p>`
	);
}

function render_outside_table(outside) {
	if (!outside || !outside.length) {
		$("#geo-outside-table").html(`<p class="text-muted">${__("No failed check-ins for selected date.")}</p>`);
		return;
	}
	const rows = outside.map(r => `
		<tr>
			<td>${r.employee}</td>
			<td>${r.geo_fence || __("N/A")}</td>
			<td>${r.distance_from_fence ? r.distance_from_fence.toFixed(0) + " m" : __("N/A")}</td>
		</tr>
	`).join("");
	$("#geo-outside-table").html(`
		<table class="table table-sm table-bordered">
			<thead><tr>
				<th>${__("Employee")}</th>
				<th>${__("Assigned Fence")}</th>
				<th>${__("Distance")}</th>
			</tr></thead>
			<tbody>${rows}</tbody>
		</table>
	`);
}

let _live_map_instance = null;

function render_live_map(checkins) {
	geo_attendance.load_leaflet(() => {
		const container = document.getElementById("geo-live-map");
		if (!container) return;

		if (_live_map_instance) {
			_live_map_instance.remove();
			_live_map_instance = null;
		}

		const map = L.map(container).setView([0, 0], 2);
		_live_map_instance = map;

		L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
			attribution: "© OpenStreetMap contributors",
		}).addTo(map);

		const bounds = [];

		checkins.forEach(c => {
			if (!c.latitude || !c.longitude) return;
			const color = c.validation_status === "Success" ? "#27ae60"
				: c.validation_status === "Failed" ? "#e74c3c"
				: "#f39c12";

			const marker = L.circleMarker([c.latitude, c.longitude], {
				radius: 7,
				color,
				fillColor: color,
				fillOpacity: 0.85,
			}).addTo(map);

			marker.bindPopup(`
				<b>${c.employee_name || c.employee}</b><br>
				${c.validation_status || ""}<br>
				${c.geo_fence ? "Fence: " + c.geo_fence : ""}<br>
				${c.distance_from_fence != null ? "Dist: " + c.distance_from_fence.toFixed(0) + " m" : ""}<br>
				${c.timestamp || ""}
			`);

			bounds.push([c.latitude, c.longitude]);
		});

		if (bounds.length) map.fitBounds(bounds, { padding: [30, 30] });
	});
}
