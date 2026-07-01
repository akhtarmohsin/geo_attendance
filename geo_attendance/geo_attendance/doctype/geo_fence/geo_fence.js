// Geo Fence client-side controller
// Renders an interactive Leaflet map, allows clicking to set coordinates,
// and draws the geofence circle.

frappe.ui.form.on("Geo Fence", {
	refresh(frm) {
		frm.add_custom_button(__("Use My Location"), () => {
			geo_attendance.get_current_position()
				.then(pos => {
					frm.set_value("latitude", pos.latitude);
					frm.set_value("longitude", pos.longitude);
					frm.save();
				})
				.catch(err => frappe.msgprint({ message: err, indicator: "red" }));
		});
		frm.trigger("render_map");
	},

	latitude(frm) { frm.trigger("render_map"); },
	longitude(frm) { frm.trigger("render_map"); },
	radius(frm) { frm.trigger("render_map"); },

	render_map(frm) {
		const container = frm.fields_dict.map_preview.$wrapper.find("#geo-fence-map")[0];
		if (!container) return;

		// Destroy previous map instance to avoid duplicate tile layers
		if (frm._geo_map) {
			frm._geo_map.remove();
			frm._geo_map = null;
		}

		const lat = parseFloat(frm.doc.latitude) || 0;
		const lng = parseFloat(frm.doc.longitude) || 0;
		const radius = parseInt(frm.doc.radius) || 100;
		const center = [lat, lng];

		geo_attendance.load_leaflet(() => {
			const map = L.map(container).setView(center, lat ? 16 : 2);
			frm._geo_map = map;

			L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
				attribution: "© OpenStreetMap contributors",
				maxZoom: 19,
			}).addTo(map);

			let marker = null;
			let circle = null;

			function placeMarker(latlng) {
				if (marker) marker.remove();
				if (circle) circle.remove();

				marker = L.marker(latlng, { draggable: true }).addTo(map);
				circle = L.circle(latlng, { radius, color: "#4f81bd", fillOpacity: 0.2 }).addTo(map);

				marker.on("dragend", e => {
					const pos = e.target.getLatLng();
					frm.set_value("latitude", parseFloat(pos.lat.toFixed(8)));
					frm.set_value("longitude", parseFloat(pos.lng.toFixed(8)));
					circle.setLatLng(pos);
				});

				frm.set_value("latitude", parseFloat(latlng.lat.toFixed(8)));
				frm.set_value("longitude", parseFloat(latlng.lng.toFixed(8)));
			}

			if (lat && lng) {
				placeMarker(L.latLng(lat, lng));
				map.fitBounds(circle ? circle.getBounds() : [center]);
			}

			map.on("click", e => placeMarker(e.latlng));
		});
	},
});
