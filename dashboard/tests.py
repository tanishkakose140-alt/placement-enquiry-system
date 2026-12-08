"""Automated tests for the dashboard app, seed command, and end-to-end workflow."""

from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import Group, User
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import StudentProfile
from accounts.permissions import COORDINATOR_GROUP_NAME, STUDENT_GROUP_NAME
from announcements.models import Announcement
from enquiries.models import Enquiry
from notifications.models import Notification
from placements.models import PlacementDrive


class DashboardTests(TestCase):
    """Tests for dashboards, student directory, reports, RBAC, and full workflows."""

    def setUp(self):
        self.coord_group, _ = Group.objects.get_or_create(name=COORDINATOR_GROUP_NAME)
        self.student_group, _ = Group.objects.get_or_create(name=STUDENT_GROUP_NAME)

        self.coordinator = User.objects.create_user(
            username="coord_dash",
            email="coord_dash@college.edu",
            password="CoordPassword@123",
            first_name="Ananya",
            last_name="Verma",
        )
        self.coordinator.groups.add(self.coord_group)

        self.student = User.objects.create_user(
            username="0101CS231001",
            email="dash_student@college.edu",
            password="StudentPassword@123",
            first_name="Aarav",
            last_name="Sharma",
        )
        self.student.groups.add(self.student_group)
        self.profile = StudentProfile.objects.create(
            user=self.student,
            enrollment_number="0101CS231001",
            branch="CSE",
            semester=7,
            cgpa=Decimal("8.60"),
            active_backlogs=0,
            contact_number="9876543210",
        )

        today = timezone.localdate()
        self.drive = PlacementDrive.objects.create(
            company_name="Infosys",
            job_role="Systems Engineer",
            job_location="Bengaluru",
            package_ctc=Decimal("6.50"),
            all_branches=False,
            eligible_branches="CSE,IT",
            min_cgpa=Decimal("7.00"),
            max_backlogs_allowed=0,
            application_start_date=today,
            application_deadline=today + timedelta(days=10),
            job_description="Software engineering role.",
            recruitment_process="Test + Interview",
            selection_stages="Test\nInterview",
            status=PlacementDrive.STATUS_OPEN,
            created_by=self.coordinator,
        )
        self.announcement = Announcement.objects.create(
            title="Infosys Drive Registration Open",
            category=Announcement.CATEGORY_DRIVE,
            related_drive=self.drive,
            content="Apply before deadline.",
            is_important=True,
            is_active=True,
            published_by=self.coordinator,
        )
        self.enquiry = Enquiry.objects.create(
            student=self.student,
            placement_drive=self.drive,
            subject="Resume format",
            category=Enquiry.CATEGORY_DOCUMENTS,
            question="Any specific resume template?",
            status=Enquiry.STATUS_RESOLVED,
        )
        Notification.objects.create(
            recipient=self.student,
            title="Notice",
            message="Unread update",
        )

    def test_student_dashboard_data(self):
        self.client.force_login(self.student)
        resp = self.client.get(reverse("dashboard:student_dashboard"))
        self.assertEqual(resp.status_code, 200)
        metrics = resp.context["metrics"]
        self.assertEqual(metrics["total_available_drives"], 1)
        self.assertEqual(metrics["new_announcements"], 1)
        self.assertEqual(metrics["total_enquiries"], 1)
        self.assertEqual(metrics["resolved_enquiries"], 1)
        self.assertEqual(metrics["unread_notifications"], 1)
        self.assertContains(resp, "Infosys")

    def test_coordinator_dashboard_statistics_and_reports(self):
        self.client.force_login(self.coordinator)
        resp = self.client.get(reverse("dashboard:coordinator_dashboard"))
        self.assertEqual(resp.status_code, 200)
        metrics = resp.context["metrics"]
        self.assertEqual(metrics["total_students"], 1)
        self.assertEqual(metrics["total_drives"], 1)
        self.assertEqual(metrics["open_drives"], 1)
        self.assertEqual(metrics["total_enquiries"], 1)
        self.assertEqual(metrics["resolved_enquiries"], 1)

        reports_resp = self.client.get(reverse("dashboard:coordinator_reports"))
        self.assertEqual(reports_resp.status_code, 200)
        self.assertEqual(reports_resp.context["resolution_rate"], 100.0)

    def test_student_directory_access_and_edit(self):
        self.client.force_login(self.coordinator)
        list_resp = self.client.get(
            reverse("dashboard:coordinator_students"), {"q": "0101CS231001"}
        )
        self.assertContains(list_resp, "Aarav Sharma")

        detail_resp = self.client.post(
            reverse("dashboard:coordinator_student_detail", args=[self.profile.pk]),
            data={
                "full_name": "Aarav Sharma",
                "email": "dash_student@college.edu",
                "enrollment_number": "0101CS231001",
                "branch": "CSE",
                "semester": 8,
                "cgpa": "8.85",
                "active_backlogs": 0,
                "contact_number": "9876543210",
                "is_active": "on",
            },
        )
        self.assertRedirects(
            detail_resp,
            reverse("dashboard:coordinator_student_detail", args=[self.profile.pk]),
        )
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.semester, 8)
        self.assertEqual(self.profile.cgpa, Decimal("8.85"))

    def test_dashboard_role_restrictions(self):
        self.assertEqual(self.client.get(reverse("dashboard:student_dashboard")).status_code, 302)
        self.assertEqual(self.client.get(reverse("dashboard:coordinator_dashboard")).status_code, 302)

        self.client.force_login(self.student)
        self.assertEqual(self.client.get(reverse("dashboard:coordinator_dashboard")).status_code, 403)
        self.assertEqual(self.client.get(reverse("dashboard:coordinator_students")).status_code, 403)
        self.assertEqual(
            self.client.get(
                reverse("dashboard:coordinator_student_detail", args=[self.profile.pk])
            ).status_code,
            403,
        )
        self.assertEqual(self.client.get(reverse("dashboard:coordinator_reports")).status_code, 403)

        self.client.force_login(self.coordinator)
        self.assertEqual(self.client.get(reverse("dashboard:student_dashboard")).status_code, 403)

    def test_end_to_end_portal_workflow(self):
        # 1. Public home page
        home_resp = self.client.get(reverse("dashboard:home"))
        self.assertEqual(home_resp.status_code, 200)
        self.assertContains(home_resp, "Infosys")

        # 2. Register a new student
        reg_resp = self.client.post(
            reverse("accounts:student_register"),
            data={
                "full_name": "Riya Patel",
                "enrollment_number": "0101IT231088",
                "email": "riya.patel@college.edu",
                "branch": "IT",
                "semester": 7,
                "cgpa": "8.40",
                "active_backlogs": 0,
                "contact_number": "9876501234",
                "password": "RiyaPassword@2026",
                "confirm_password": "RiyaPassword@2026",
            },
        )
        self.assertRedirects(reg_resp, reverse("accounts:student_login"))

        # 3-7. Student login, dashboard, browse/filter drives, check eligibility
        login_resp = self.client.post(
            reverse("accounts:student_login"),
            data={"username": "riya.patel@college.edu", "password": "RiyaPassword@2026"},
        )
        self.assertRedirects(login_resp, reverse("dashboard:student_dashboard"))
        self.assertEqual(self.client.get(reverse("dashboard:student_dashboard")).status_code, 200)

        drive_filter_resp = self.client.get(
            reverse("placements:drive_list"), {"q": "Infosys", "branch": "IT"}
        )
        self.assertContains(drive_filter_resp, "Infosys")
        drive_detail = self.client.get(reverse("placements:drive_detail", args=[self.drive.pk]))
        self.assertContains(drive_detail, "Eligible")

        # 8. Submit enquiry
        self.client.post(
            reverse("enquiries:submit_enquiry"),
            data={
                "subject": "Infosys test platform query",
                "category": Enquiry.CATEGORY_TECHNICAL,
                "placement_drive": self.drive.pk,
                "question": "Will the online test allow Python 3?",
            },
        )
        submitted_enq = Enquiry.objects.get(subject="Infosys test platform query")
        self.assertEqual(submitted_enq.status, Enquiry.STATUS_SUBMITTED)
        self.client.post(reverse("accounts:logout"))

        # 9-13. Coordinator login, view enquiry, mark Under Review, respond & resolve
        self.client.post(
            reverse("accounts:coordinator_login"),
            data={"username": "coord_dash@college.edu", "password": "CoordPassword@123"},
        )
        self.assertEqual(
            self.client.get(
                reverse("enquiries:coordinator_enquiry_detail", args=[submitted_enq.enquiry_id])
            ).status_code,
            200,
        )
        self.client.post(
            reverse("enquiries:coordinator_update_status", args=[submitted_enq.enquiry_id]),
            data={"status": Enquiry.STATUS_UNDER_REVIEW},
        )
        self.client.post(
            reverse("enquiries:coordinator_enquiry_detail", args=[submitted_enq.enquiry_id]),
            data={
                "message": "Yes, Python 3 is supported in the test environment.",
                "status": Enquiry.STATUS_RESOLVED,
            },
        )
        self.client.post(reverse("accounts:logout"))

        # 14-19. Student logs back in, checks response, status, notifications, announcements, and 403
        self.client.post(
            reverse("accounts:student_login"),
            data={"username": "riya.patel@college.edu", "password": "RiyaPassword@2026"},
        )
        student_detail = self.client.get(
            reverse("enquiries:student_enquiry_detail", args=[submitted_enq.enquiry_id])
        )
        self.assertContains(student_detail, "Yes, Python 3 is supported")
        self.assertContains(student_detail, "Resolved")

        notif_resp = self.client.get(reverse("notifications:notification_list"))
        self.assertContains(notif_resp, submitted_enq.enquiry_id)
        ann_resp = self.client.get(reverse("announcements:announcement_list"))
        self.assertContains(ann_resp, "Infosys Drive Registration Open")
        self.assertEqual(
            self.client.get(reverse("dashboard:coordinator_dashboard")).status_code,
            403,
        )

    def test_seed_demo_data_command_is_idempotent(self):
        call_command("seed_demo_data")
        counts_first = (
            User.objects.count(),
            StudentProfile.objects.count(),
            PlacementDrive.objects.count(),
            Enquiry.objects.count(),
            Announcement.objects.count(),
            Notification.objects.count(),
        )
        call_command("seed_demo_data")
        counts_second = (
            User.objects.count(),
            StudentProfile.objects.count(),
            PlacementDrive.objects.count(),
            Enquiry.objects.count(),
            Announcement.objects.count(),
            Notification.objects.count(),
        )
        self.assertEqual(counts_first, counts_second)
