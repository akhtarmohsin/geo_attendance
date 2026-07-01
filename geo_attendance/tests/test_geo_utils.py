"""Unit tests for geo_utils — haversine, fence validation, caching."""

import unittest

import frappe
from frappe.utils import nowdate

from geo_attendance.api.geo_utils import (
    haversine_distance,
    validate_location_against_fences,
    get_employee_geo_fences,
)


class TestHaversineDistance(unittest.TestCase):
    """Pure-math tests for the Haversine distance formula."""

    def test_same_point_is_zero(self):
        d = haversine_distance(51.5074, -0.1278, 51.5074, -0.1278)
        self.assertAlmostEqual(d, 0.0, places=3)

    def test_known_distance_london_paris(self):
        # London (51.5074, -0.1278) → Paris (48.8566, 2.3522) ≈ 340 km
        d = haversine_distance(51.5074, -0.1278, 48.8566, 2.3522)
        self.assertAlmostEqual(d / 1000, 340, delta=5)

    def test_symmetry(self):
        d1 = haversine_distance(10.0, 20.0, 11.0, 21.0)
        d2 = haversine_distance(11.0, 21.0, 10.0, 20.0)
        self.assertAlmostEqual(d1, d2, places=6)

    def test_north_pole_to_equator(self):
        # Quarter circumference ≈ 10,007 km
        d = haversine_distance(90.0, 0.0, 0.0, 0.0)
        self.assertAlmostEqual(d / 1000, 10007, delta=10)

    def test_short_distance(self):
        # 100 metres north approximately = 0.0009 degrees lat
        d = haversine_distance(51.0, 0.0, 51.0009, 0.0)
        self.assertGreater(d, 90)
        self.assertLess(d, 110)


class TestGeoFenceValidation(unittest.TestCase):
    """Integration tests for validate_location_against_fences.

    These require a running Frappe + test DB with geo_attendance installed.
    Run via: bench run-tests --app geo_attendance
    """

    def setUp(self):
        frappe.set_user("Administrator")
        self._cleanup()
        self._create_test_data()

    def tearDown(self):
        self._cleanup()
        frappe.set_user("Administrator")

    def _cleanup(self):
        frappe.db.delete("Employee Geo Assignment", {"employee": "__test_emp_geo__"})
        frappe.db.delete("Geo Fence", {"geo_fence_name": "__test_fence__"})
        for emp_name in frappe.db.get_all(
            "Employee", {"employee_name": "__Test Geo Emp__"}, pluck="name"
        ):
            frappe.db.delete("Employee", {"name": emp_name})
        frappe.db.commit()

    def _create_test_data(self):
        # Create a minimal Employee
        if not frappe.db.exists("Employee", {"employee_name": "__Test Geo Emp__"}):
            emp = frappe.get_doc(
                {
                    "doctype": "Employee",
                    "employee_name": "__Test Geo Emp__",
                    "first_name": "__Test Geo Emp__",
                    "company": frappe.defaults.get_global_default("company"),
                    "gender": "Male",
                    "date_of_joining": nowdate(),
                    "employment_type": "Full-time",
                }
            )
            emp.flags.ignore_mandatory = True
            emp.insert(ignore_permissions=True)
            self.employee = emp.name
        else:
            self.employee = frappe.db.get_value(
                "Employee", {"employee_name": "__Test Geo Emp__"}, "name"
            )

        # Create a Geo Fence centred on (0, 0) with 100 m radius
        fence = frappe.get_doc(
            {
                "doctype": "Geo Fence",
                "geo_fence_name": "__test_fence__",
                "company": frappe.defaults.get_global_default("company"),
                "latitude": 0.0,
                "longitude": 0.0,
                "radius": 100,
                "active": 1,
            }
        )
        fence.flags.ignore_permissions = True
        fence.insert()
        self.fence = fence.name

        # Assign fence to employee
        assignment = frappe.get_doc(
            {
                "doctype": "Employee Geo Assignment",
                "employee": self.employee,
                "geo_fence": self.fence,
                "effective_from": nowdate(),
                "active": 1,
                "priority": 1,
            }
        )
        assignment.flags.ignore_permissions = True
        assignment.insert()
        frappe.db.commit()

    def test_inside_fence_succeeds(self):
        # 50 m north of (0,0) = inside 100 m fence
        result = validate_location_against_fences(
            employee=self.employee,
            latitude=0.00045,  # ~50 m north
            longitude=0.0,
            accuracy=5.0,
        )
        self.assertEqual(result["status"], "Success")
        self.assertLess(result["distance"], 100)

    def test_outside_fence_fails(self):
        # 500 m north = outside 100 m fence
        result = validate_location_against_fences(
            employee=self.employee,
            latitude=0.0045,  # ~500 m north
            longitude=0.0,
            accuracy=5.0,
        )
        self.assertEqual(result["status"], "Failed")
        self.assertGreater(result["distance"], 100)

    def test_poor_gps_accuracy_rejected(self):
        # accuracy = 200 m when threshold = 100 m
        result = validate_location_against_fences(
            employee=self.employee,
            latitude=0.00045,
            longitude=0.0,
            accuracy=200.0,
        )
        self.assertEqual(result["status"], "Failed")
        self.assertIn("accuracy", result["message"].lower())

    def test_no_assignment_fails(self):
        # Employee with no geo assignment
        result = validate_location_against_fences(
            employee="__nonexistent__",
            latitude=0.0,
            longitude=0.0,
            accuracy=5.0,
        )
        self.assertEqual(result["status"], "Failed")

    def test_geo_fences_for_employee(self):
        fences = get_employee_geo_fences(self.employee)
        self.assertEqual(len(fences), 1)
        self.assertEqual(fences[0]["name"], self.fence)


class TestGeoFenceDocType(unittest.TestCase):
    """DocType-level validation tests."""

    def test_invalid_latitude_rejected(self):
        doc = frappe.get_doc(
            {
                "doctype": "Geo Fence",
                "geo_fence_name": "__bad_lat_fence__",
                "company": frappe.defaults.get_global_default("company"),
                "latitude": 95.0,  # invalid
                "longitude": 0.0,
                "radius": 100,
            }
        )
        with self.assertRaises(frappe.ValidationError):
            doc.validate()

    def test_zero_radius_rejected(self):
        doc = frappe.get_doc(
            {
                "doctype": "Geo Fence",
                "geo_fence_name": "__zero_radius__",
                "company": frappe.defaults.get_global_default("company"),
                "latitude": 0.0,
                "longitude": 0.0,
                "radius": 0,
            }
        )
        with self.assertRaises(frappe.ValidationError):
            doc.validate()

    def test_valid_fence_passes(self):
        doc = frappe.get_doc(
            {
                "doctype": "Geo Fence",
                "geo_fence_name": "__valid_fence_test__",
                "company": frappe.defaults.get_global_default("company"),
                "latitude": 24.8607,
                "longitude": 67.0011,
                "radius": 200,
            }
        )
        # Should not raise
        doc.validate()
