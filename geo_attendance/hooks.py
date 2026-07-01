"""
Geo Attendance - Frappe App Hooks
Integrates geo-fencing attendance with ERPNext and Frappe HR without
modifying core code.
"""

app_name = "geo_attendance"
app_title = "Geo Attendance"
app_publisher = "Frappe"
app_description = "Geo-Fencing Attendance for ERPNext and Frappe HR"
app_email = "developers@frappe.io"
app_license = "MIT"
app_version = "1.0.0"

# Required apps
required_apps = ["frappe", "erpnext", "hrms"]

# DocTypes to install as fixtures
fixtures = [
    {
        "doctype": "Custom Field",
        "filters": [["module", "=", "Geo Attendance"]],
    },
    {
        "doctype": "Role",
        "filters": [["name", "in", ["Geo Attendance Manager", "Geo Attendance User"]]],
    },
]

# DocType hooks
doc_events = {
    "Employee Checkin": {
        "before_insert": "geo_attendance.api.checkin.validate_geo_checkin",
        "after_insert": "geo_attendance.api.checkin.log_checkin_audit",
    },
}

# Scheduled tasks
scheduler_events = {
    "daily": [
        "geo_attendance.api.notifications.send_daily_attendance_summary",
    ],
    "hourly": [
        "geo_attendance.api.cache.refresh_geo_fence_cache",
    ],
}

# Website routes
website_route_rules = [
    {"from_route": "/geo-attendance-checkin", "to_route": "geo_attendance_checkin"},
]

# Whitelisted methods
# (defined inline via @frappe.whitelist decorator in api modules)

# App includes
app_include_js = [
    "/assets/geo_attendance/js/geo_attendance.js",
]

app_include_css = [
    "/assets/geo_attendance/css/geo_attendance.css",
]

# Doctype JS overrides (extends, not replaces)
doctype_js = {
    "Employee Checkin": "public/js/employee_checkin_extend.js",
}

# On app install
after_install = "geo_attendance.setup.install.after_install"
after_migrate = "geo_attendance.setup.install.after_migrate"
before_uninstall = "geo_attendance.setup.install.before_uninstall"

# Override doctype classes (for extending without core modification)
override_doctype_class = {}

# Permission query conditions
permission_query_conditions = {
    "Geo Attendance Log": "geo_attendance.api.permissions.get_log_permission_query",
}

# Has permission
has_permission = {
    "Geo Attendance Log": "geo_attendance.api.permissions.has_log_permission",
}

# Override whitelisted methods
override_whitelisted_methods = {}

# Jinja methods/filters
jinja = {
    "methods": [],
    "filters": [],
}
