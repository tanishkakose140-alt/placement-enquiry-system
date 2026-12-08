"""Automated tests for the notifications app."""

from decimal import Decimal

from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.urls import reverse

from accounts.models import StudentProfile
from accounts.permissions import COORDINATOR_GROUP_NAME, STUDENT_GROUP_NAME
from enquiries.models import Enquiry
from notifications.models import Notification


class NotificationsTests(TestCase):
    """Tests for notification generation, unread counts, and mark-as-read actions."""

    def setUp(self):
        self.coord_group, _ = Group.objects.get_or_create(name=COORDINATOR_GROUP_NAME)
        self.student_group, _ = Group.objects.get_or_create(name=STUDENT_GROUP_NAME)

        self.coordinator = User.objects.create_user(
            username="coord_notif",
            email="coord_notif@college.edu",
            password="CoordPassword@123",
            first_name="T&P",
            last_name="Coordinator",
        )
        self.coordinator.groups.add(self.coord_group)

        self.student = User.objects.create_user(
            username="0101CS231077",
            email="notif_student@college.edu",
            password="StudentPassword@123",
        )
        self.student.groups.add(self.student_group)
        StudentProfile.objects.create(
            user=self.student,
            enrollment_number="0101CS231077",
            branch="CSE",
            semester=7,
            cgpa=Decimal("8.10"),
        )

        self.other_student = User.objects.create_user(
            username="0101CS231078",
            email="other_notif@college.edu",
            password="StudentPassword@123",
        )
        self.other_student.groups.add(self.student_group)
        StudentProfile.objects.create(
            user=self.other_student,
            enrollment_number="0101CS231078",
            branch="CSE",
            semester=7,
            cgpa=Decimal("7.50"),
        )

        self.enquiry = Enquiry.objects.create(
            student=self.student,
            subject="Document format question",
            category=Enquiry.CATEGORY_DOCUMENTS,
            question="Should resume be PDF?",
        )

    def test_notifications_generated_on_status_change_and_response(self):
        self.client.force_login(self.coordinator)
        self.client.post(
            reverse("enquiries:coordinator_update_status", args=[self.enquiry.enquiry_id]),
            data={"status": Enquiry.STATUS_UNDER_REVIEW},
        )
        self.assertEqual(
            Notification.objects.filter(
                recipient=self.student,
                notification_type=Notification.TYPE_STATUS_CHANGE,
                is_read=False,
            ).count(),
            1,
        )

        self.client.post(
            reverse("enquiries:coordinator_enquiry_detail", args=[self.enquiry.enquiry_id]),
            data={"message": "Yes, PDF format is mandatory.", "status": Enquiry.STATUS_RESOLVED},
        )
        self.assertEqual(
            Notification.objects.filter(
                recipient=self.student,
                notification_type=Notification.TYPE_ENQUIRY_RESPONSE,
                is_read=False,
            ).count(),
            1,
        )
        self.assertEqual(
            Notification.objects.filter(recipient=self.student, is_read=False).count(),
            3,
        )

    def test_mark_read_unread_counts_and_ownership(self):
        n1 = Notification.objects.create(
            recipient=self.student,
            title="Notice 1",
            message="Body 1",
            link=reverse("enquiries:student_enquiry_detail", args=[self.enquiry.enquiry_id]),
        )
        n2 = Notification.objects.create(
            recipient=self.student,
            title="Notice 2",
            message="Body 2",
        )

        self.client.force_login(self.student)
        dash = self.client.get(reverse("dashboard:student_dashboard"))
        self.assertEqual(dash.context["unread_notification_count"], 2)

        # Other student cannot mark this student's notification read
        self.client.force_login(self.other_student)
        forbidden = self.client.post(reverse("notifications:mark_read", args=[n1.pk]))
        self.assertEqual(forbidden.status_code, 404)

        # Owner opens notification with open_link=1 -> marks read and redirects
        self.client.force_login(self.student)
        open_resp = self.client.post(
            reverse("notifications:mark_read", args=[n1.pk]),
            data={"open_link": "1"},
        )
        self.assertRedirects(
            open_resp,
            reverse("enquiries:student_enquiry_detail", args=[self.enquiry.enquiry_id]),
        )
        n1.refresh_from_db()
        self.assertTrue(n1.is_read)

        unread_page = self.client.get(
            reverse("notifications:notification_list"), {"filter": "unread"}
        )
        self.assertEqual(unread_page.context["unread_notification_count"], 1)
        self.assertContains(unread_page, "Notice 2")
        self.assertNotContains(unread_page, "Notice 1")

        # Mark all remaining notifications read
        all_read_resp = self.client.post(reverse("notifications:mark_all_read"))
        self.assertRedirects(all_read_resp, reverse("notifications:notification_list"))
        n2.refresh_from_db()
        self.assertTrue(n2.is_read)
        self.assertEqual(
            Notification.objects.filter(recipient=self.student, is_read=False).count(),
            0,
        )
