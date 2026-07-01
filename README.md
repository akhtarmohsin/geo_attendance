# Geo Attendance

> Location-based attendance enforcement for **ERPNext** and **Frappe HR**
> Built on the Frappe Framework (v15 / v17)

---

## Overview

**Geo Attendance** lets employees check in only when they are physically within a predefined GPS boundary (geo-fence). It integrates non-invasively with Frappe HR's `Employee Checkin` DocType using hooks, custom fields, and a dedicated API layer — no core files are modified.

---

## Requirements

| Dependency | Version |
|---|---|
| Python | 3.10+ |
| Frappe Framework | v15 / v17 |
| ERPNext | v15 / v17 |
| Frappe HR (hrms) | v15 / v17 |
| MariaDB | 10.6+ |
| Node.js | 18+ |

---

## Installation

```bash
# 1. Get the app
bench get-app geo_attendance https://github.com/your-org/geo_attendance

# 2. Install on a site
bench --site your-site.local install-app geo_attendance

# 3. Run migrations (creates custom fields automatically)
bench --site your-site.local migrate

# 4. Build front-end assets
bench build --app geo_attendance

# 5. Restart
bench restart
```

---

## Quick Start

### 1. Configure Settings

Navigate to **Geo Attendance → Geo Attendance Settings** and configure:

- Enable Geo Attendance ✅
- Default Radius (e.g. 100 m)
- GPS Accuracy Threshold (e.g. 100 m)
- Map Provider (OpenStreetMap or Google Maps)
- Email alert recipients

### 2. Create a Geo Fence

1. Go to **Geo Attendance → Geo Fence → New**
2. Click on the interactive map to pin your location (or type lat/lng manually)
3. Set the radius in metres
4. Save → the circle is drawn automatically

### 3. Assign Fence to Employee

1. Go to **Geo Attendance → Employee Geo Assignment → New**
2. Select Employee and Geo Fence
3. Set `Effective From` date
4. Save

### 4. Employee Check-In

On the **Employee Checkin** form:

1. Click **Geo Attendance → Capture GPS & Check In**
2. Browser requests location permission
3. A map preview shows your position relative to the fence
4. Confirm → check-in is saved with validation status

---

## Architecture

```
geo_attendance/
├── doctype/
│   ├── geo_fence/                   # Master geo-fence locations
│   ├── employee_geo_assignment/     # Maps employees ↔ fences
│   ├── geo_attendance_settings/     # Singleton settings
│   └── geo_attendance_log/          # Immutable audit trail
├── api/
│   ├── geo_utils.py                 # Haversine, fence lookup, bypass logic
│   ├── checkin.py                   # doc_events + REST API
│   ├── dashboard.py                 # Dashboard data endpoints
│   ├── notifications.py             # Email alerts
│   ├── permissions.py               # Row-level security
│   └── cache.py                     # Cache invalidation
├── page/
│   └── geo_attendance_dashboard/    # Admin live dashboard
├── report/
│   ├── geo_attendance_report/
│   ├── failed_validation_report/
│   ├── employee_location_history/
│   ├── attendance_distance_report/
│   ├── geo_fence_utilization/
│   ├── branch_attendance_report/
│   └── department_attendance_report/
├── public/
│   ├── js/geo_attendance.js          # Leaflet loader, GPS capture, map render
│   ├── js/employee_checkin_extend.js # Employee Checkin form extension
│   └── css/geo_attendance.css
├── setup/install.py                  # After-install + migrate hooks
├── patches/                          # Database migration patches
├── fixtures/                         # Roles + custom fields fixtures
└── tests/                            # Unit + integration tests
```

---

## Key Design Decisions

| Decision | Rationale |
|---|---|
| Haversine formula (pure Python) | No PostGIS or external spatial dependencies required |
| `before_insert` hook on Employee Checkin | Validate and reject **before** the record is saved |
| Immutable Geo Attendance Log | Audit records block `save` and `delete` at the DocType controller level |
| Frappe cache for fence lookups | Avoid redundant DB queries for organisations with thousands of employees |
| Custom fields via `setup.py` | Fields survive `bench migrate` and `bench clear-cache` without touching core |
| `@frappe.whitelist()` APIs | REST-compatible, CSRF-protected, role-gated endpoints |

---

## Roles

| Role | Access |
|---|---|
| **Geo Attendance Manager** | Full CRUD on all Geo Attendance doctypes, all reports, dashboard |
| **Geo Attendance User** | Read-only on Geo Fence and own logs |
| **HR Manager** | Dashboard and reports (via standard Frappe HR role) |

---

## REST API Reference

All endpoints require an active Frappe session or API key/secret.

| Method | Endpoint | Description |
|---|---|---|
| GET | `geo_attendance.api.checkin.validate_attendance` | Pre-validate GPS without creating a checkin |
| POST | `geo_attendance.api.checkin.checkin_with_geo` | Create a geo-validated Employee Checkin |
| GET | `geo_attendance.api.checkin.get_attendance_status` | Today's checkin summary for an employee |
| GET | `geo_attendance.api.checkin.get_employee_geo_fence_data` | Assigned fences for map display |
| GET | `geo_attendance.api.dashboard.get_dashboard_data` | Aggregated stats for the dashboard |
| GET | `geo_attendance.api.dashboard.get_live_checkin_map` | Live check-in coordinates |

Example:

```bash
curl -X POST https://your-site.local/api/method/geo_attendance.api.checkin.validate_attendance \
  -H "Authorization: token api_key:api_secret" \
  -d "employee=EMP-0001&latitude=24.8607&longitude=67.0011&accuracy=10"
```

---

## Running Tests

```bash
bench run-tests --app geo_attendance
```

Tests cover:

- Haversine distance formula correctness
- Inside / outside fence validation
- GPS accuracy threshold rejection
- Bypass logic (WFH, On Duty, holidays)
- Audit log immutability
- Role-based permission queries

---

## Bypass Rules

Geo-fence validation is **automatically skipped** when any of the following apply (all configurable in Settings):

1. **Public holiday** — employee's holiday list contains today
2. **Weekly off** — holiday is marked as weekly off
3. **Approved WFH** — active Leave Application with type "Work From Home"
4. **On Duty** — approved Attendance Request with reason "On Duty"
5. **Field Employee** — employment type contains "field"
6. **Geo Attendance disabled** globally in settings

---

## Uninstalling

```bash
bench --site your-site.local uninstall-app geo_attendance
```

Custom fields added to `Employee Checkin` are removed automatically via the `before_uninstall` hook.

---

## License

MIT
