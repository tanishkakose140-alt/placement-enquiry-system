"""Automated tests for the announcements app."""

from decimal import Decimal

from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.urls import reverse

from accounts.models import StudentProfile
from accounts.permissions import COORDINATOR_GROUP_NAME, STUDENT_GROUP_NAME
from announcements.models import Announcement
from notifications.models import Notification


class AnnouncementsTests(TestCase):
    """Tests for announcement CRUD, visibility, and coordinator-only permissions."""

    def setUp(self):
        self.coord_group, _ = Group.objects.get_or_create(name=COORDINATOR_GROUP_NAME)
        self.student_group, _ = Group.objects.get_or_create(name=STUDENT_GROUP_NAME)

        self.coordinator = User.objects.create_user(
            username="coord_ann",
            email="coord_ann@college.edu",
            password="CoordPassword@123",
        )
        self.coordinator.groups.add(self.coord_group)

        self.student = User.objects.create_user(
            username="0101CS231050",
            email="ann_student@college.edu",
            password="StudentPassword@123",
        )
        self.student.groups.add(self.student_group)
        StudentProfile.objects.create(
            user=self.student,
            enrollment_number="0101CS231050",
            branch="CSE",
            semester=7,
            cgpa=Decimal("8.00"),
        )

    def test_create_and_display_announcements(self):
        self.client.force_login(self.coordinator)
        resp = self.client.post(
            reverse("announcements:create_announcement"),
            data={
                "title": "TCS Pre-Placement Talk",
                "category": Announcement.CATEGORY_DRIVE,
                "content": "Join Auditorium A at 10 AM.",
                "is_important": "on",
                "is_active": "on",
            },
        )
        self.assertRedirects(resp, reverse("announcements:manage_announcements"))
        ann = Announcement.objects.get(title="TCS Pre-Placement Talk")
        self.assertEqual(ann.published_by, self.coordinator)
        self.assertEqual(
            Notification.objects.filter(
                recipient=self.student,
                related_announcement=ann,
                notification_type=Notification.TYPE_ANNOUNCEMENT,
            ).count(),
            1,
        )

        self.client.logout()
        public_resp = self.client.get(reverse("announcements:announcement_list"))
        self.assertContains(public_resp, "TCS Pre-Placement Talk")

    def test_edit_and_delete_announcements(self):
        ann = Announcement.objects.create(
            title="Old Notice",
            category=Announcement.CATEGORY_GENERAL,
            content="Initial details",
            is_important=False,
            is_active=True,
            published_by=self.coordinator,
        )
        self.client.force_login(self.coordinator)
        edit_resp = self.client.post(
            reverse("announcements:edit_announcement", args=[ann.pk]),
            data={
                "title": "Updated Notice",
                "category": Announcement.CATEGORY_DEADLINE,
                "content": "Updated details",
                "is_important": "",
                "is_active": "",
            },
        )
        self.assertRedirects(edit_resp, reverse("announcements:manage_announcements"))
        ann.refresh_from_db()
        self.assertEqual(ann.title, "Updated Notice")
        self.assertFalse(ann.is_active)

        public_resp = self.client.get(reverse("announcements:announcement_list"))
        self.assertNotContains(public_resp, "Updated Notice")

        del_resp = self.client.post(
            reverse("announcements:delete_announcement", args=[ann.pk])
        )
        self.assertRedirects(del_resp, reverse("announcements:manage_announcements"))
        self.assertFalse(Announcement.objects.filter(pk=ann.pk).exists())

    def test_coordinator_only_permissions(self):
        ann = Announcement.objects.create(
            title="Protected Notice",
            category=Announcement.CATEGORY_GENERAL,
            content="Details",
            published_by=self.coordinator,
        )
        self.client.force_login(self.student)
        protected_calls = [
            ("get", reverse("announcements:manage_announcements")),
            ("get", reverse("announcements:create_announcement")),
            ("post", reverse("announcements:create_announcement")),
            ("post", reverse("announcements:edit_announcement", args=[ann.pk])),
            ("post", reverse("announcements:delete_announcement", args=[ann.pk])),
        ]
        for method, url in protected_calls:
            resp = getattr(self.client, method)(url)
            self.assertEqual(resp.status_code, 403, f"Expected 403 for {method} {url}")
