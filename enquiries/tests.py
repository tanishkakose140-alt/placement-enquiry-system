"""Automated tests for the enquiries app."""

from datetime import timedelta
from decimal import Decimal
import shutil
import tempfile

from django.contrib.auth.models import Group, User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import StudentProfile
from accounts.permissions import COORDINATOR_GROUP_NAME, STUDENT_GROUP_NAME
from enquiries.models import Enquiry, EnquiryResponse, EnquiryStatusHistory
from notifications.models import Notification
from placements.models import PlacementDrive


_TEMP_MEDIA = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=_TEMP_MEDIA)
class EnquiriesTests(TestCase):
    """Tests for enquiry submission, unique IDs, status flow, responses, and isolation."""

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(_TEMP_MEDIA, ignore_errors=True)

    def setUp(self):
        self.coord_group, _ = Group.objects.get_or_create(name=COORDINATOR_GROUP_NAME)
        self.student_group, _ = Group.objects.get_or_create(name=STUDENT_GROUP_NAME)

        self.coordinator = User.objects.create_user(
            username="coord_enq",
            email="coord_enq@college.edu",
            password="CoordPassword@123",
            first_name="Dr. Ritu",
            last_name="Sinha",
        )
        self.coordinator.groups.add(self.coord_group)

        self.student1 = User.objects.create_user(
            username="0101CS231001",
            email="s1@college.edu",
            password="StudentPassword@123",
            first_name="Aarav",
            last_name="Sharma",
        )
        self.student1.groups.add(self.student_group)
        StudentProfile.objects.create(
            user=self.student1,
            enrollment_number="0101CS231001",
            branch="CSE",
            semester=7,
            cgpa=Decimal("8.50"),
        )

        self.student2 = User.objects.create_user(
            username="0101IT231002",
            email="s2@college.edu",
            password="StudentPassword@123",
            first_name="Priya",
            last_name="Nair",
        )
        self.student2.groups.add(self.student_group)
        StudentProfile.objects.create(
            user=self.student2,
            enrollment_number="0101IT231002",
            branch="IT",
            semester=7,
            cgpa=Decimal("7.80"),
        )

        today = timezone.localdate()
        self.drive = PlacementDrive.objects.create(
            company_name="TechNova",
            job_role="SDE",
            job_location="Bengaluru",
            package_ctc=Decimal("9.00"),
            all_branches=True,
            min_cgpa=Decimal("7.00"),
            application_start_date=today,
            application_deadline=today + timedelta(days=7),
            job_description="Backend dev",
            recruitment_process="Test + Interview",
            selection_stages="Test\nInterview",
            status=PlacementDrive.STATUS_OPEN,
            created_by=self.coordinator,
        )

    def test_submit_enquiry_generates_unique_id_and_submitted_status(self):
        self.client.force_login(self.student1)
        pdf = SimpleUploadedFile("transcript.pdf", b"%PDF-1.4 demo", content_type="application/pdf")
        resp1 = self.client.post(
            reverse("enquiries:submit_enquiry"),
            data={
                "subject": "Marksheet query",
                "category": Enquiry.CATEGORY_DOCUMENTS,
                "placement_drive": self.drive.pk,
                "question": "Can I upload provisional marksheet?",
                "attachment": pdf,
            },
        )
        enq1 = Enquiry.objects.get(subject="Marksheet query")
        self.assertRedirects(
            resp1,
            reverse("enquiries:student_enquiry_detail", args=[enq1.enquiry_id]),
        )
        self.assertEqual(enq1.status, Enquiry.STATUS_SUBMITTED)
        self.assertTrue(enq1.enquiry_id.startswith(f"ENQ-{timezone.now().year}-"))
        self.assertEqual(
            EnquiryStatusHistory.objects.filter(enquiry=enq1, new_status=Enquiry.STATUS_SUBMITTED).count(),
            1,
        )

        resp2 = self.client.post(
            reverse("enquiries:submit_enquiry"),
            data={
                "subject": "Schedule query",
                "category": Enquiry.CATEGORY_SCHEDULE,
                "question": "What time does the PPT start?",
            },
        )
        enq2 = Enquiry.objects.get(subject="Schedule query")
        self.assertEqual(resp2.status_code, 302)
        self.assertNotEqual(enq1.enquiry_id, enq2.enquiry_id)

    def test_student_sees_only_own_enquiries_and_cannot_access_others(self):
        enq1 = Enquiry.objects.create(
            student=self.student1,
            placement_drive=self.drive,
            subject="Student 1 question",
            category=Enquiry.CATEGORY_ELIGIBILITY,
            question="Am I eligible?",
        )
        enq2 = Enquiry.objects.create(
            student=self.student2,
            placement_drive=self.drive,
            subject="Student 2 secret question",
            category=Enquiry.CATEGORY_OTHER,
            question="Private detail",
        )

        self.client.force_login(self.student1)
        list_resp = self.client.get(reverse("enquiries:student_enquiry_list"))
        self.assertContains(list_resp, enq1.enquiry_id)
        self.assertNotContains(list_resp, enq2.enquiry_id)

        own_detail = self.client.get(
            reverse("enquiries:student_enquiry_detail", args=[enq1.enquiry_id])
        )
        self.assertEqual(own_detail.status_code, 200)

        other_detail = self.client.get(
            reverse("enquiries:student_enquiry_detail", args=[enq2.enquiry_id])
        )
        self.assertEqual(other_detail.status_code, 403)

    def test_coordinator_updates_status_and_saves_response(self):
        enq = Enquiry.objects.create(
            student=self.student1,
            placement_drive=self.drive,
            subject="Cutoff clarification",
            category=Enquiry.CATEGORY_ELIGIBILITY,
            question="Is 8.50 enough?",
        )

        # Student cannot access coordinator enquiry endpoints
        self.client.force_login(self.student1)
        self.assertEqual(
            self.client.get(reverse("enquiries:coordinator_enquiry_list")).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(
                reverse("enquiries:coordinator_update_status", args=[enq.enquiry_id]),
                data={"status": Enquiry.STATUS_UNDER_REVIEW},
            ).status_code,
            403,
        )

        # Coordinator marks Under Review
        self.client.force_login(self.coordinator)
        status_resp = self.client.post(
            reverse("enquiries:coordinator_update_status", args=[enq.enquiry_id]),
            data={"status": Enquiry.STATUS_UNDER_REVIEW},
        )
        self.assertRedirects(
            status_resp,
            reverse("enquiries:coordinator_enquiry_detail", args=[enq.enquiry_id]),
        )
        enq.refresh_from_db()
        self.assertEqual(enq.status, Enquiry.STATUS_UNDER_REVIEW)
        self.assertIsNone(enq.resolved_at)

        # Coordinator responds and marks Resolved
        reply_resp = self.client.post(
            reverse("enquiries:coordinator_enquiry_detail", args=[enq.enquiry_id]),
            data={
                "message": "Yes, 8.50 meets the cutoff criteria.",
                "status": Enquiry.STATUS_RESOLVED,
            },
        )
        self.assertRedirects(
            reply_resp,
            reverse("enquiries:coordinator_enquiry_detail", args=[enq.enquiry_id]),
        )
        enq.refresh_from_db()
        self.assertEqual(enq.status, Enquiry.STATUS_RESOLVED)
        self.assertIsNotNone(enq.resolved_at)
        self.assertEqual(
            EnquiryResponse.objects.filter(enquiry=enq).count(),
            1,
        )
        self.assertEqual(
            Notification.objects.filter(recipient=self.student1, related_enquiry=enq).count(),
            3,  # 1 from Under Review + 1 response + 1 Resolved
        )
