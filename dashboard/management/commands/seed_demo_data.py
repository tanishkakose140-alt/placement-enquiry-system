"""Management command to populate idempotent demo data for the Placement Enquiry System."""

from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand
from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from accounts.models import StudentProfile
from accounts.permissions import COORDINATOR_GROUP_NAME, STUDENT_GROUP_NAME
from announcements.models import Announcement
from enquiries.models import Enquiry, EnquiryResponse, EnquiryStatusHistory
from notifications.models import Notification
from placements.models import PlacementDrive


DEMO_COORDINATOR = {
    "username": "coordinator_demo",
    "email": "coordinator@college.edu",
    "password": "Coord@12345",
    "first_name": "Ananya",
    "last_name": "Verma",
}

DEMO_STUDENTS = [
    {
        "enrollment_number": "0101CS231001",
        "email": "aarav.demo@college.edu",
        "password": "Student@12345",
        "first_name": "Aarav",
        "last_name": "Sharma",
        "branch": "CSE",
        "semester": 7,
        "cgpa": Decimal("8.65"),
        "active_backlogs": 0,
        "contact_number": "9876543210",
    },
    {
        "enrollment_number": "0101IT231014",
        "email": "priya.demo@college.edu",
        "password": "Student@12345",
        "first_name": "Priya",
        "last_name": "Nair",
        "branch": "IT",
        "semester": 7,
        "cgpa": Decimal("7.40"),
        "active_backlogs": 0,
        "contact_number": "9876543211",
    },
    {
        "enrollment_number": "0101EC231022",
        "email": "rohan.demo@college.edu",
        "password": "Student@12345",
        "first_name": "Rohan",
        "last_name": "Mehta",
        "branch": "ECE",
        "semester": 6,
        "cgpa": Decimal("6.20"),
        "active_backlogs": 1,
        "contact_number": "9876543212",
    },
    {
        "enrollment_number": "0101ME231008",
        "email": "neha.demo@college.edu",
        "password": "Student@12345",
        "first_name": "Neha",
        "last_name": "Kulkarni",
        "branch": "ME",
        "semester": 7,
        "cgpa": Decimal("7.90"),
        "active_backlogs": 0,
        "contact_number": "9876543213",
    },
]


class Command(BaseCommand):
    help = "Load idempotent demo accounts, placement drives, enquiries, responses, announcements, and notifications."

    @transaction.atomic
    def handle(self, *args, **options):
        today = timezone.localdate()

        coord_group, _ = Group.objects.get_or_create(name=COORDINATOR_GROUP_NAME)
        student_group, _ = Group.objects.get_or_create(name=STUDENT_GROUP_NAME)

        coordinator, coord_created = User.objects.get_or_create(
            username=DEMO_COORDINATOR["username"],
            defaults={
                "email": DEMO_COORDINATOR["email"],
                "first_name": DEMO_COORDINATOR["first_name"],
                "last_name": DEMO_COORDINATOR["last_name"],
                "is_active": True,
            },
        )
        if coord_created:
            coordinator.set_password(DEMO_COORDINATOR["password"])
            coordinator.save()
        coordinator.groups.add(coord_group)

        students = {}
        for item in DEMO_STUDENTS:
            user, user_created = User.objects.get_or_create(
                username=item["enrollment_number"],
                defaults={
                    "email": item["email"],
                    "first_name": item["first_name"],
                    "last_name": item["last_name"],
                    "is_active": True,
                },
            )
            if user_created:
                user.set_password(item["password"])
                user.save()
            user.groups.add(student_group)

            StudentProfile.objects.get_or_create(
                user=user,
                defaults={
                    "enrollment_number": item["enrollment_number"],
                    "branch": item["branch"],
                    "semester": item["semester"],
                    "cgpa": item["cgpa"],
                    "active_backlogs": item["active_backlogs"],
                    "contact_number": item["contact_number"],
                },
            )
            students[item["enrollment_number"]] = user

        drives_spec = [
            {
                "company_name": "TechNova Solutions",
                "job_role": "Software Development Engineer",
                "job_location": "Bengaluru / Hybrid",
                "package_ctc": Decimal("9.50"),
                "package_display": "9.50 - 11.00 LPA",
                "all_branches": False,
                "eligible_branches": "CSE,IT,AI_DS,MCA",
                "min_cgpa": Decimal("7.50"),
                "max_backlogs_allowed": 0,
                "application_start_date": today - timedelta(days=3),
                "application_deadline": today + timedelta(days=12),
                "status": PlacementDrive.STATUS_OPEN,
                "job_description": "Design, build, and test scalable backend services and APIs for enterprise cloud products.",
                "required_skills": "Python, Django, SQL, Data Structures, REST APIs",
                "required_documents": "Updated Resume (PDF)\nCollege ID Card\nAcademic Marksheets (Sem 1-6)",
                "recruitment_process": "Online coding assessment followed by two technical interviews and an HR discussion.",
                "selection_stages": "Online Coding Test\nTechnical Interview Round 1\nTechnical Interview Round 2\nHR Interview",
                "additional_instructions": "Ensure your college email ID is active for test link delivery.",
            },
            {
                "company_name": "Apex Analytics Corp",
                "job_role": "Associate Data Analyst",
                "job_location": "Pune",
                "package_ctc": Decimal("6.80"),
                "package_display": "",
                "all_branches": True,
                "eligible_branches": "",
                "min_cgpa": Decimal("6.50"),
                "max_backlogs_allowed": 0,
                "application_start_date": today - timedelta(days=1),
                "application_deadline": today + timedelta(days=18),
                "status": PlacementDrive.STATUS_OPEN,
                "job_description": "Analyze business datasets, build KPI dashboards, and collaborate with product teams.",
                "required_skills": "SQL, Python, Excel, Statistics, Power BI",
                "required_documents": "Updated Resume\nGovernment Photo ID",
                "recruitment_process": "Aptitude + SQL test followed by case study and HR round.",
                "selection_stages": "Aptitude & SQL Screening\nCase Study Interview\nHR Discussion",
                "additional_instructions": "Open to all branches meeting CGPA and backlog rules.",
            },
            {
                "company_name": "VoltGrid Systems",
                "job_role": "Embedded & Automation Engineer",
                "job_location": "Hyderabad",
                "package_ctc": Decimal("7.20"),
                "package_display": "7.20 LPA",
                "all_branches": False,
                "eligible_branches": "ECE,EE,ME",
                "min_cgpa": Decimal("7.00"),
                "max_backlogs_allowed": 0,
                "application_start_date": today + timedelta(days=4),
                "application_deadline": today + timedelta(days=25),
                "status": PlacementDrive.STATUS_UPCOMING,
                "job_description": "Develop firmware, industrial control software, and hardware validation tools.",
                "required_skills": "C, C++, Embedded Systems, Microcontrollers",
                "required_documents": "Resume\nAcademic Transcripts",
                "recruitment_process": "Pre-placement talk followed by core technical test and panel interview.",
                "selection_stages": "Pre-Placement Talk\nCore Technical Test\nPanel Interview",
                "additional_instructions": "Pre-placement talk attendance is mandatory.",
            },
            {
                "company_name": "CloudCrest Digital",
                "job_role": "Graduate Engineer Trainee",
                "job_location": "Noida",
                "package_ctc": Decimal("5.40"),
                "package_display": "5.40 LPA",
                "all_branches": False,
                "eligible_branches": "CSE,IT,ECE,EE",
                "min_cgpa": Decimal("6.00"),
                "max_backlogs_allowed": 1,
                "application_start_date": today - timedelta(days=20),
                "application_deadline": today - timedelta(days=5),
                "status": PlacementDrive.STATUS_CLOSED,
                "job_description": "Join rotational engineering cohorts across cloud infrastructure and QA automation.",
                "required_skills": "Linux, Git, Networking Basics, Java or Python",
                "required_documents": "Resume\n10th & 12th Certificates",
                "recruitment_process": "Shortlisting completed; final interview results awaited.",
                "selection_stages": "Aptitude Test\nTechnical Interview\nHR Round",
                "additional_instructions": "Registrations are now closed.",
            },
        ]

        drives = {}
        for spec in drives_spec:
            drive, _ = PlacementDrive.objects.get_or_create(
                company_name=spec["company_name"],
                job_role=spec["job_role"],
                defaults={**spec, "created_by": coordinator},
            )
            drives[spec["company_name"]] = drive

        announcements_spec = [
            {
                "title": "TechNova Solutions Pre-Placement Talk Schedule",
                "category": Announcement.CATEGORY_DRIVE,
                "related_drive": drives["TechNova Solutions"],
                "content": "TechNova Solutions will host an interactive Pre-Placement Talk on Friday at 11:00 AM in Seminar Hall B. Eligible CSE, IT, AI&DS, and MCA students are advised to attend.",
                "is_important": True,
                "is_active": True,
            },
            {
                "title": "Mandatory Academic Transcript Verification Window",
                "category": Announcement.CATEGORY_DOCUMENTS,
                "related_drive": None,
                "content": "All final-year students participating in campus drives must verify their latest CGPA and active backlog status on their Student Profile before the drive deadline.",
                "is_important": True,
                "is_active": True,
            },
            {
                "title": "Apex Analytics Corp Registration Deadline Reminder",
                "category": Announcement.CATEGORY_DEADLINE,
                "related_drive": drives["Apex Analytics Corp"],
                "content": "Applications for Apex Analytics Corp (Associate Data Analyst) close soon. Ensure your resume highlights SQL and analytics projects.",
                "is_important": False,
                "is_active": True,
            },
        ]

        created_announcements = []
        for spec in announcements_spec:
            ann, _ = Announcement.objects.get_or_create(
                title=spec["title"],
                defaults={**spec, "published_by": coordinator},
            )
            created_announcements.append(ann)

        enquiries_spec = [
            {
                "student": students["0101CS231001"],
                "placement_drive": drives["TechNova Solutions"],
                "subject": "Clarification on provisional marksheet upload for TechNova drive",
                "category": Enquiry.CATEGORY_DOCUMENTS,
                "question": "My semester 6 official marksheet is awaiting university stamp. Can I attach the ERP grade card for the TechNova application?",
                "target_status": Enquiry.STATUS_RESOLVED,
                "response_text": "Yes, a signed provisional ERP grade sheet is accepted during registration. Please bring the original stamped marksheet at the time of HR verification.",
            },
            {
                "student": students["0101IT231014"],
                "placement_drive": drives["TechNova Solutions"],
                "subject": "CGPA rounding rule for 7.40 vs 7.50 cutoff",
                "category": Enquiry.CATEGORY_ELIGIBILITY,
                "question": "My current CGPA is 7.40 and TechNova lists 7.50 minimum. Is there any relaxation after semester 7 internal grades?",
                "target_status": Enquiry.STATUS_UNDER_REVIEW,
                "response_text": "We have shared your query with the TechNova campus recruiting team and are awaiting confirmation on strict cutoff rules.",
            },
            {
                "student": students["0101EC231022"],
                "placement_drive": drives["VoltGrid Systems"],
                "subject": "Venue and reporting time for VoltGrid Pre-Placement Talk",
                "category": Enquiry.CATEGORY_SCHEDULE,
                "question": "Will the VoltGrid Systems pre-placement talk be held offline in Auditorium A or online via video call?",
                "target_status": Enquiry.STATUS_SUBMITTED,
                "response_text": None,
            },
        ]

        for spec in enquiries_spec:
            enquiry, created = Enquiry.objects.get_or_create(
                student=spec["student"],
                subject=spec["subject"],
                defaults={
                    "placement_drive": spec["placement_drive"],
                    "category": spec["category"],
                    "question": spec["question"],
                    "status": Enquiry.STATUS_SUBMITTED,
                },
            )
            if created:
                EnquiryStatusHistory.objects.create(
                    enquiry=enquiry,
                    old_status="",
                    new_status=Enquiry.STATUS_SUBMITTED,
                    changed_by=spec["student"],
                    note="Enquiry submitted by student.",
                )

                if spec["target_status"] != Enquiry.STATUS_SUBMITTED:
                    enquiry.status = spec["target_status"]
                    enquiry.save()

                    EnquiryStatusHistory.objects.create(
                        enquiry=enquiry,
                        old_status=Enquiry.STATUS_SUBMITTED,
                        new_status=spec["target_status"],
                        changed_by=coordinator,
                        note="Status updated alongside coordinator response.",
                    )

                if spec["response_text"]:
                    EnquiryResponse.objects.create(
                        enquiry=enquiry,
                        responder=coordinator,
                        message=spec["response_text"],
                    )
                    Notification.objects.get_or_create(
                        recipient=spec["student"],
                        related_enquiry=enquiry,
                        notification_type=Notification.TYPE_ENQUIRY_RESPONSE,
                        defaults={
                            "title": f"New Response on {enquiry.enquiry_id}",
                            "message": f"{coordinator.get_full_name()} responded to your enquiry '{enquiry.subject}'.",
                            "link": reverse("enquiries:student_enquiry_detail", args=[enquiry.enquiry_id]),
                        },
                    )
                    Notification.objects.get_or_create(
                        recipient=spec["student"],
                        related_enquiry=enquiry,
                        notification_type=Notification.TYPE_STATUS_CHANGE,
                        defaults={
                            "title": f"Enquiry {enquiry.enquiry_id} Status Updated",
                            "message": f"Your enquiry '{enquiry.subject}' is now marked as {enquiry.get_status_display()}.",
                            "link": reverse("enquiries:student_enquiry_detail", args=[enquiry.enquiry_id]),
                        },
                    )

        for ann in created_announcements:
            if ann.is_important and ann.is_active:
                for student_user in students.values():
                    Notification.objects.get_or_create(
                        recipient=student_user,
                        related_announcement=ann,
                        notification_type=Notification.TYPE_ANNOUNCEMENT,
                        defaults={
                            "title": f"Important Notice: {ann.title}",
                            "message": ann.content[:220],
                            "link": reverse("announcements:announcement_list"),
                        },
                    )

        self.stdout.write(self.style.SUCCESS("Demo data seeded successfully (idempotent)."))
        self.stdout.write("")
        self.stdout.write("Demo Login Credentials:")
        self.stdout.write(
            f"  Coordinator -> Username: {DEMO_COORDINATOR['username']} | Email: {DEMO_COORDINATOR['email']} | Password: {DEMO_COORDINATOR['password']}"
        )
        for item in DEMO_STUDENTS:
            self.stdout.write(
                f"  Student ({item['branch']}) -> Enrollment: {item['enrollment_number']} | Email: {item['email']} | Password: {item['password']}"
            )
