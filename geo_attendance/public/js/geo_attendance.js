/**
 * geo_attendance.js
 * Shared namespace loaded on all Frappe pages.
 * Provides GPS capture, Leaflet loader, and geofence utilities.
 */

window.geo_attendance = window.geo_attendance || {};

/* ── Leaflet loader ────────────────────────────────────────────────────── */

geo_attendance._leaflet_loaded = false;
geo_attendance._leaflet_callbacks = [];

/**
 * Dynamically load Leaflet CSS + JS from CDN, then invoke cb().
 * Subsequent calls invoke cb() immediately after the first load.
 */
geo_attendance.load_leaflet = function (cb) {
	if (geo_attendance._leaflet_loaded) { cb(); return; }
	geo_attendance._leaflet_callbacks.push(cb);
	if (geo_attendance._leaflet_loading) return;
	geo_attendance._leaflet_loading = true;

	const css = document.createElement("link");
	css.rel = "stylesheet";
	css.href = "https://unpkg.com/leaflet@1.9.4/dist/leaflet.css";
	document.head.appendChild(css);

	const script = document.createElement("script");
	script.src = "https://unpkg.com/leaflet@1.9.4/dist/leaflet.js";
	script.onload = () => {
		geo_attendance._leaflet_loaded = true;
		geo_attendance._leaflet_callbacks.forEach(fn => fn());
		geo_attendance._leaflet_callbacks = [];
	};
	document.head.appendChild(script);
};

/* ── GPS capture ───────────────────────────────────────────────────────── */

/**
 * Request the browser's high-accuracy GPS position.
 * Returns a Promise that resolves to { latitude, longitude, accuracy, timestamp }.
 *
 * @param {Object} options
 * @param {number} options.timeout      Max wait ms (default 15000)
 * @param {number} options.retries      Number of retry attempts (default 3)
 * @param {number} options.accuracyMin  Reject readings worse than this value in metres (default 100)
 */
geo_attendance.get_current_position = function ({
	timeout = 15000,
	retries = 3,
	accuracyMin = 100,
} = {}) {
	return new Promise((resolve, reject) => {
		if (!navigator.geolocation) {
			reject(__("Geolocation is not supported by your browser."));
			return;
		}

		let attempt = 0;

		function try_once() {
			attempt++;
			navigator.geolocation.getCurrentPosition(
				pos => {
					const { latitude, longitude, accuracy } = pos.coords;
					if (accuracy > accuracyMin && attempt < retries) {
						// accuracy too poor — retry
						setTimeout(try_once, 1000);
						return;
					}
					resolve({ latitude, longitude, accuracy, timestamp: pos.timestamp });
				},
				err => {
					if (attempt < retries && err.code !== err.PERMISSION_DENIED) {
						setTimeout(try_once, 1000);
						return;
					}
					switch (err.code) {
						case err.PERMISSION_DENIED:
							reject(__("Location permission denied. Please allow location access and try again."));
							break;
						case err.POSITION_UNAVAILABLE:
							reject(__("GPS signal unavailable. Please move to an open area."));
							break;
						case err.TIMEOUT:
							reject(__("GPS timed out. Please try again."));
							break;
						default:
							reject(__("Failed to obtain GPS location."));
					}
				},
				{ enableHighAccuracy: true, timeout, maximumAge: 0 }
			);
		}

		try_once();
	});
};

/* ── Map rendering helper ──────────────────────────────────────────────── */

/**
 * Render a read-only geofence map inside *container* (DOM element or selector).
 *
 * @param {HTMLElement|string} container
 * @param {Object} options
 * @param {number}   options.lat          Centre latitude
 * @param {number}   options.lng          Centre longitude
 * @param {number}   options.radius       Fence radius in metres
 * @param {number}   [options.emp_lat]    Employee latitude (optional)
 * @param {number}   [options.emp_lng]    Employee longitude (optional)
 * @param {boolean}  [options.inside]     true = inside (green), false = outside (red)
 * @param {number}   [options.distance]   Distance in metres (shown in popup)
 */
geo_attendance.render_map = function (container, options) {
	const el = typeof container === "string" ? document.querySelector(container) : container;
	if (!el) return;

	geo_attendance.load_leaflet(() => {
		const map = L.map(el).setView([options.lat, options.lng], 16);

		L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
			attribution: "© OpenStreetMap contributors",
			maxZoom: 19,
		}).addTo(map);

		const fenceColor = options.inside === false ? "#e74c3c" : "#2ecc71";

		// Geofence circle
		const circle = L.circle([options.lat, options.lng], {
			radius: options.radius,
			color: fenceColor,
			fillOpacity: 0.15,
		}).addTo(map);

		// Fence centre marker
		L.marker([options.lat, options.lng], {
			icon: L.divIcon({ className: "geo-fence-centre-icon", html: "📍", iconSize: [24, 24] }),
		})
			.addTo(map)
			.bindPopup(`<b>Geo Fence Centre</b><br>Radius: ${options.radius} m`);

		if (options.emp_lat != null && options.emp_lng != null) {
			const empColor = options.inside === false ? "#e74c3c" : "#27ae60";
			const empMarker = L.circleMarker([options.emp_lat, options.emp_lng], {
				radius: 8,
				color: empColor,
				fillColor: empColor,
				fillOpacity: 0.9,
			}).addTo(map);

			const distLabel = options.distance != null ? `<br>Distance: ${options.distance.toFixed(0)} m` : "";
			const statusLabel = options.inside === false ? "Outside Geo Fence" : "Inside Geo Fence";
			empMarker.bindPopup(`<b>Your Location</b><br>${statusLabel}${distLabel}`).openPopup();

			// Line from fence centre to employee
			L.polyline(
				[[options.lat, options.lng], [options.emp_lat, options.emp_lng]],
				{ color: empColor, dashArray: "6 4", weight: 2 }
			).addTo(map);

			// Fit both points
			map.fitBounds(
				L.latLngBounds(
					[[options.lat, options.lng], [options.emp_lat, options.emp_lng]]
				).pad(0.3)
			);
		} else {
			map.fitBounds(circle.getBounds().pad(0.2));
		}
	});
};

/* ── Employee Checkin page integration ────────────────────────────────── */

/**
 * Called from employee_checkin_extend.js after GPS capture.
 * Shows a confirmation dialog with map preview before submitting.
 */
geo_attendance.confirm_checkin = function (frm, gps) {
	const dialog = new frappe.ui.Dialog({
		title: __("Confirm Check-In Location"),
		fields: [
			{
				fieldname: "map_html",
				fieldtype: "HTML",
				options: `<div id="ga-confirm-map" style="height:300px;width:100%;border-radius:6px;"></div>
					<p style="margin-top:8px;font-size:13px;">
						<b>${__("GPS Accuracy")}:</b> ${gps.accuracy.toFixed(0)} m
					</p>`,
			},
		],
		primary_action_label: __("Check In"),
		primary_action() {
			dialog.hide();
			frm.set_value("latitude", gps.latitude);
			frm.set_value("longitude", gps.longitude);
			frm.set_value("gps_accuracy", gps.accuracy);
			frm.save();
		},
	});
	dialog.show();

	// Render map after dialog is mounted
	setTimeout(() => {
		const fences = frm._geo_fences || [];
		const primary = fences[0];
		if (primary) {
			geo_attendance.render_map("#ga-confirm-map", {
				lat: primary.latitude,
				lng: primary.longitude,
				radius: primary.radius,
				emp_lat: gps.latitude,
				emp_lng: gps.longitude,
				inside: frm._geo_validation_inside,
				distance: frm._geo_distance,
			});
		}
	}, 200);
};
