"""Integration tests for the checkin API and audit log."""

import unittest
from unittest.mock import MagicMock, patch

import frappe


class TestCheckinAPI(unittest.TestCase):
    def setUp(self):
        frappe.set_user("Administrator")

    def test_validate_geo_checkin_no_gps_bypassed(self):
        """A checkin with no GPS coords should be bypassed, not rejected."""
        from geo_attendance.api.checkin import validate_geo_checkin

        doc = MagicMock()
        doc.employee = "EMP-0001"
        doc.latitude = None
        doc.longitude = None
        doc.gps_accuracy = None
        doc.geo_validation_status = None
        doc.geo_validation_message = None

        with patch("geo_attendance.api.checkin.get_settings") as mock_settings:
            mock_settings.return_value = MagicMock(enable_geo_attendance=True)
            validate_geo_checkin(doc)

        self.assertEqual(doc.geo_validation_status, "Bypassed")

    def test_validate_geo_checkin_disabled(self):
        """When geo attendance is disabled, hook should do nothing."""
        from geo_attendance.api.checkin import validate_geo_checkin

        doc = MagicMock()
        doc.latitude = 0.0
        doc.longitude = 0.0
        doc.geo_validation_status = None

        with patch("geo_attendance.api.checkin.get_settings") as mock_settings:
            mock_settings.return_value = MagicMock(enable_geo_attendance=False)
            validate_geo_checkin(doc)

        # status should not have been set
        self.assertIsNone(doc.geo_validation_status)

    def test_audit_log_not_created_when_disabled(self):
        """Audit log should not insert when enable_audit_log=False."""
        from geo_attendance.api.checkin import log_checkin_audit

        doc = MagicMock()
        doc.employee = "EMP-0001"

        with patch("geo_attendance.api.checkin.get_settings") as mock_settings:
            mock_settings.return_value = MagicMock(enable_audit_log=False)
            with patch("frappe.new_doc") as mock_new_doc:
                log_checkin_audit(doc)
                mock_new_doc.assert_not_called()


class TestPermissions(unittest.TestCase):
    """Permission helper tests."""

    def test_manager_sees_all(self):
        from geo_attendance.api.permissions import get_log_permission_query

        with patch("frappe.get_roles", return_value=["Geo Attendance Manager"]):
            result = get_log_permission_query("some_user@example.com")
        self.assertEqual(result, "")

    def test_regular_user_sees_own(self):
        from geo_attendance.api.permissions import get_log_permission_query

        with (
            patch("frappe.get_roles", return_value=["Employee"]),
            patch("frappe.db.get_value", return_value="EMP-0001"),
        ):
            result = get_log_permission_query("user@example.com")
        self.assertIn("EMP-0001", result)
