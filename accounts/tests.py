"""Automated tests for the accounts app."""

import re
from decimal import Decimal

from django.contrib.auth.models import Group, User
from django.core import mail
from django.test import TestCase
from django.urls import reverse

from accounts.models import StudentProfile
from accounts.permissions import COORDINATOR_GROUP_NAME, STUDENT_GROUP_NAME


class AccountsTests(TestCase):
    """Tests covering registration, validation, auth, profile update, reset, and RBAC."""

    def setUp(self):
        self.coord_group, _ = Group.objects.get_or_create(name=COORDINATOR_GROUP_NAME)
        self.student_group, _ = Group.objects.get_or_create(name=STUDENT_GROUP_NAME)

        self.coordinator = User.objects.create_user(
            username="coord1",
            email="coord1@college.edu",
            password="CoordPassword@123",
            first_name="Meera",
            last_name="Iyer",
        )
        self.coordinator.groups.add(self.coord_group)

        self.existing_student = User.objects.create_user(
            username="0101CS231001",
            email="existing@college.edu",
            password="StudentPassword@123",
            first_name="Aarav",
            last_name="Sharma",
        )
        self.existing_student.groups.add(self.student_group)
        self.existing_profile = StudentProfile.objects.create(
            user=self.existing_student,
            enrollment_number="0101CS231001",
            branch="CSE",
            semester=7,
            cgpa=Decimal("8.50"),
            active_backlogs=0,
            contact_number="9876543210",
        )

    def _registration_payload(self, **overrides):
        data = {
            "full_name": "Karan Verma",
            "enrollment_number": "0101IT231099",
            "email": "karan.verma@college.edu",
            "branch": "IT",
            "semester": 6,
            "cgpa": "8.10",
            "active_backlogs": 0,
            "contact_number": "9123456789",
            "password": "StrongPass@2026",
            "confirm_password": "StrongPass@2026",
        }
        data.update(overrides)
        return data

    def test_student_registration_success(self):
        response = self.client.post(
            reverse("accounts:student_register"),
            data=self._registration_payload(),
        )
        self.assertRedirects(response, reverse("accounts:student_login"))
        user = User.objects.get(email="karan.verma@college.edu")
        self.assertTrue(user.check_password("StrongPass@2026"))
        self.assertNotEqual(user.password, "StrongPass@2026")
        self.assertTrue(user.groups.filter(name=STUDENT_GROUP_NAME).exists())
        self.assertEqual(user.student_profile.enrollment_number, "0101IT231099")
        self.assertEqual(user.student_profile.branch, "IT")

    def test_duplicate_enrollment_number_rejected(self):
        response = self.client.post(
            reverse("accounts:student_register"),
            data=self._registration_payload(enrollment_number="0101cs231001"),
        )
        self.assertEqual(response.status_code, 200)
        self.assertFormError(
            response.context["form"],
            "enrollment_number",
            "This enrollment number is already registered.",
        )

    def test_duplicate_email_rejected(self):
        response = self.client.post(
            reverse("accounts:student_register"),
            data=self._registration_payload(email="EXISTING@college.edu"),
        )
        self.assertEqual(response.status_code, 200)
        self.assertFormError(
            response.context["form"],
            "email",
            "An account with this email address already exists.",
        )

    def test_student_login_by_email_and_logout(self):
        login_resp = self.client.post(
            reverse("accounts:student_login"),
            data={"username": "existing@college.edu", "password": "StudentPassword@123"},
        )
        self.assertRedirects(login_resp, reverse("dashboard:student_dashboard"))

        get_logout = self.client.get(reverse("accounts:logout"))
        self.assertEqual(get_logout.status_code, 405)

        post_logout = self.client.post(reverse("accounts:logout"))
        self.assertRedirects(post_logout, reverse("dashboard:home"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_coordinator_login_and_student_blocked_on_coordinator_login(self):
        student_attempt = self.client.post(
            reverse("accounts:coordinator_login"),
            data={"username": "existing@college.edu", "password": "StudentPassword@123"},
        )
        self.assertEqual(student_attempt.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

        coord_resp = self.client.post(
            reverse("accounts:coordinator_login"),
            data={"username": "coord1@college.edu", "password": "CoordPassword@123"},
        )
        self.assertRedirects(coord_resp, reverse("dashboard:coordinator_dashboard"))

    def test_student_profile_update_preserves_enrollment(self):
        self.client.force_login(self.existing_student)
        resp = self.client.post(
            reverse("accounts:student_profile"),
            data={
                "full_name": "Aarav K. Sharma",
                "email": "existing@college.edu",
                "branch": "CSE",
                "semester": 8,
                "cgpa": "8.90",
                "active_backlogs": 0,
                "contact_number": "9988776655",
                "enrollment_number": "HACKED999",
            },
        )
        self.assertRedirects(resp, reverse("accounts:student_profile"))
        self.existing_profile.refresh_from_db()
        self.existing_student.refresh_from_db()
        self.assertEqual(self.existing_profile.enrollment_number, "0101CS231001")
        self.assertEqual(self.existing_profile.semester, 8)
        self.assertEqual(self.existing_profile.cgpa, Decimal("8.90"))
        self.assertEqual(self.existing_student.get_full_name(), "Aarav K. Sharma")

    def test_password_reset_workflow(self):
        resp = self.client.post(
            reverse("accounts:password_reset"),
            data={"email": "existing@college.edu"},
        )
        self.assertRedirects(resp, reverse("accounts:password_reset_done"))
        self.assertEqual(len(mail.outbox), 1)

        match = re.search(r"(/accounts/reset/[^/\s]+/[^/\s]+/)", mail.outbox[0].body)
        self.assertIsNotNone(match)
        reset_path = match.group(1)

        confirm_get = self.client.get(reset_path, follow=True)
        self.assertEqual(confirm_get.status_code, 200)
        confirm_url = confirm_get.request["PATH_INFO"]

        confirm_post = self.client.post(
            confirm_url,
            data={
                "new_password1": "NewStrongPass@999",
                "new_password2": "NewStrongPass@999",
            },
        )
        self.assertRedirects(confirm_post, reverse("accounts:password_reset_complete"))
        self.existing_student.refresh_from_db()
        self.assertTrue(self.existing_student.check_password("NewStrongPass@999"))

    def test_role_based_access_and_safe_redirect(self):
        anon_resp = self.client.get(reverse("dashboard:coordinator_dashboard"))
        self.assertEqual(anon_resp.status_code, 302)
        self.assertIn(reverse("accounts:coordinator_login"), anon_resp.url)

        self.client.force_login(self.existing_student)
        student_to_coord = self.client.get(reverse("dashboard:coordinator_dashboard"))
        self.assertEqual(student_to_coord.status_code, 403)

        self.client.force_login(self.coordinator)
        coord_to_student = self.client.get(reverse("dashboard:student_dashboard"))
        self.assertEqual(coord_to_student.status_code, 403)

        self.client.logout()
        unsafe_next = self.client.post(
            reverse("accounts:student_login") + "?next=//evil.example.com",
            data={"username": "existing@college.edu", "password": "StudentPassword@123"},
        )
        self.assertRedirects(unsafe_next, reverse("dashboard:student_dashboard"))
