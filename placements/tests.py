"""Automated tests for the placements app."""

from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import StudentProfile
from accounts.permissions import COORDINATOR_GROUP_NAME, STUDENT_GROUP_NAME
from placements.models import PlacementDrive


class PlacementsTests(TestCase):
    """Tests for placement drive CRUD, search/filtering, eligibility, and RBAC."""

    def setUp(self):
        self.coord_group, _ = Group.objects.get_or_create(name=COORDINATOR_GROUP_NAME)
        self.student_group, _ = Group.objects.get_or_create(name=STUDENT_GROUP_NAME)

        self.coordinator = User.objects.create_user(
            username="coord_place",
            email="coord_place@college.edu",
            password="CoordPassword@123",
        )
        self.coordinator.groups.add(self.coord_group)

        self.student_cse = User.objects.create_user(
            username="0101CS231010",
            email="cse@college.edu",
            password="StudentPassword@123",
        )
        self.student_cse.groups.add(self.student_group)
        self.profile_cse = StudentProfile.objects.create(
            user=self.student_cse,
            enrollment_number="0101CS231010",
            branch="CSE",
            semester=7,
            cgpa=Decimal("8.20"),
            active_backlogs=0,
        )

        self.student_ce = User.objects.create_user(
            username="0101CE231011",
            email="ce@college.edu",
            password="StudentPassword@123",
        )
        self.student_ce.groups.add(self.student_group)
        self.profile_ce = StudentProfile.objects.create(
            user=self.student_ce,
            enrollment_number="0101CE231011",
            branch="CE",
            semester=7,
            cgpa=Decimal("6.80"),
            active_backlogs=1,
        )

        today = timezone.localdate()
        self.drive_ece = PlacementDrive.objects.create(
            company_name="ElectroCore",
            job_role="Hardware Engineer",
            job_location="Hyderabad",
            package_ctc=Decimal("7.50"),
            all_branches=False,
            eligible_branches="CSE,ECE",
            min_cgpa=Decimal("7.50"),
            max_backlogs_allowed=0,
            application_start_date=today,
            application_deadline=today + timedelta(days=10),
            job_description="Circuit design and verification.",
            recruitment_process="Written test + Interview",
            selection_stages="Test\nInterview",
            status=PlacementDrive.STATUS_OPEN,
            created_by=self.coordinator,
        )
        self.drive_all = PlacementDrive.objects.create(
            company_name="GlobalSoft",
            job_role="Graduate Analyst",
            job_location="Pune",
            package_ctc=Decimal("10.00"),
            all_branches=True,
            eligible_branches="",
            min_cgpa=Decimal("6.50"),
            max_backlogs_allowed=0,
            application_start_date=today,
            application_deadline=today + timedelta(days=20),
            job_description="Analytics and software support.",
            recruitment_process="Aptitude + HR",
            selection_stages="Aptitude\nHR",
            status=PlacementDrive.STATUS_UPCOMING,
            created_by=self.coordinator,
        )

    def _drive_payload(self, **overrides):
        today = timezone.localdate()
        data = {
            "company_name": "FinEdge Tech",
            "job_role": "Backend Engineer",
            "job_location": "Bengaluru",
            "package_ctc": "12.00",
            "package_display": "12.00 LPA",
            "all_branches": "",
            "branches_select": ["CSE", "IT"],
            "min_cgpa": "7.00",
            "max_backlogs_allowed": "0",
            "application_start_date": str(today),
            "application_deadline": str(today + timedelta(days=15)),
            "status": PlacementDrive.STATUS_OPEN,
            "job_description": "Build financial APIs.",
            "required_skills": "Python, Django",
            "required_documents": "Resume",
            "recruitment_process": "Coding + Interview",
            "selection_stages": "Coding Test\nTechnical Interview",
            "additional_instructions": "Carry ID card.",
        }
        data.update(overrides)
        return data

    def test_create_and_display_placement_drive(self):
        self.client.force_login(self.coordinator)
        resp = self.client.post(
            reverse("placements:create_drive"),
            data=self._drive_payload(),
        )
        self.assertRedirects(resp, reverse("placements:manage_drives"))
        created = PlacementDrive.objects.get(company_name="FinEdge Tech")
        self.assertEqual(created.eligible_branches, "CSE,IT")

        list_resp = self.client.get(reverse("placements:drive_list"))
        self.assertContains(list_resp, "FinEdge Tech")
        detail_resp = self.client.get(
            reverse("placements:drive_detail", args=[created.pk])
        )
        self.assertContains(detail_resp, "Backend Engineer")

    def test_update_and_archive_drive(self):
        self.client.force_login(self.coordinator)
        edit_resp = self.client.post(
            reverse("placements:edit_drive", args=[self.drive_ece.pk]),
            data=self._drive_payload(
                company_name="ElectroCore Updated",
                job_role="Hardware Engineer",
                branches_select=["CSE", "ECE"],
            ),
        )
        self.assertRedirects(edit_resp, reverse("placements:manage_drives"))
        self.drive_ece.refresh_from_db()
        self.assertEqual(self.drive_ece.company_name, "ElectroCore Updated")

        arch_resp = self.client.post(
            reverse("placements:toggle_archive_drive", args=[self.drive_ece.pk])
        )
        self.assertRedirects(arch_resp, reverse("placements:manage_drives"))
        self.drive_ece.refresh_from_db()
        self.assertTrue(self.drive_ece.is_archived)

        self.client.force_login(self.student_cse)
        public_list = self.client.get(reverse("placements:drive_list"))
        self.assertNotContains(public_list, "ElectroCore Updated")
        archived_detail = self.client.get(
            reverse("placements:drive_detail", args=[self.drive_ece.pk])
        )
        self.assertEqual(archived_detail.status_code, 404)

    def test_search_and_filter_drives_exact_branch(self):
        resp_q = self.client.get(reverse("placements:drive_list"), {"q": "ElectroCore"})
        self.assertContains(resp_q, "ElectroCore")
        self.assertNotContains(resp_q, "GlobalSoft")

        # Filtering by Civil Engineering (CE) must not falsely match ECE
        resp_ce = self.client.get(reverse("placements:drive_list"), {"branch": "CE"})
        self.assertNotContains(resp_ce, "ElectroCore")
        self.assertContains(resp_ce, "GlobalSoft")

        resp_pkg = self.client.get(
            reverse("placements:drive_list"), {"min_package": "9.0"}
        )
        self.assertContains(resp_pkg, "GlobalSoft")
        self.assertNotContains(resp_pkg, "ElectroCore")

    def test_eligibility_checking(self):
        status_ok, _, _ = self.drive_ece.check_student_eligibility(self.profile_cse)
        self.assertEqual(status_ok, "ELIGIBLE")

        status_no, _, reasons = self.drive_ece.check_student_eligibility(self.profile_ce)
        self.assertEqual(status_no, "NOT_ELIGIBLE")
        self.assertEqual(len(reasons), 3)  # branch, CGPA, and active backlogs

        self.profile_ce.cgpa = None
        self.profile_ce.save()
        status_inc, _, missing = self.drive_ece.check_student_eligibility(self.profile_ce)
        self.assertEqual(status_inc, "INCOMPLETE")
        self.assertTrue(any("CGPA" in m for m in missing))

    def test_students_cannot_modify_placement_drives(self):
        self.client.force_login(self.student_cse)
        urls = [
            ("get", reverse("placements:manage_drives")),
            ("get", reverse("placements:create_drive")),
            ("post", reverse("placements:create_drive")),
            ("post", reverse("placements:edit_drive", args=[self.drive_ece.pk])),
            ("post", reverse("placements:toggle_archive_drive", args=[self.drive_ece.pk])),
            ("post", reverse("placements:delete_drive", args=[self.drive_ece.pk])),
        ]
        for method, url in urls:
            resp = getattr(self.client, method)(url)
            self.assertEqual(resp.status_code, 403, f"Expected 403 for {method} {url}")
