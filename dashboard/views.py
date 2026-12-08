"""Views for Home Page, Student Dashboard, Coordinator Dashboard, Students & Reports."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render

from accounts.forms import CoordinatorStudentEditForm
from accounts.models import BRANCH_CHOICES, StudentProfile
from accounts.permissions import coordinator_required, is_coordinator, student_required
from announcements.models import Announcement
from enquiries.models import Enquiry
from notifications.models import Notification
from placements.models import PlacementDrive


def home_view(request):
    """Public landing page displaying live database placement drives and announcements."""
    active_drives = PlacementDrive.objects.filter(is_archived=False)
    latest_drives = active_drives.order_by("-created_at")[:6]
    latest_announcements = Announcement.objects.filter(is_active=True)[:5]

    stats = {
        "total_drives": active_drives.count(),
        "open_drives": active_drives.filter(status=PlacementDrive.STATUS_OPEN).count(),
        "registered_students": StudentProfile.objects.count(),
        "resolved_enquiries": Enquiry.objects.filter(
            status=Enquiry.STATUS_RESOLVED
        ).count(),
    }

    return render(
        request,
        "home.html",
        {
            "latest_drives": latest_drives,
            "latest_announcements": latest_announcements,
            "stats": stats,
        },
    )


@login_required
def post_login_redirect_view(request):
    """Route authenticated users to their role-appropriate dashboard."""
    if is_coordinator(request.user):
        return redirect("dashboard:coordinator_dashboard")
    return redirect("dashboard:student_dashboard")


@student_required
def student_dashboard_view(request):
    """Personalized student dashboard built strictly from live database records."""
    profile = request.user.student_profile

    available_drives_qs = PlacementDrive.objects.filter(
        is_archived=False,
        status__in=[PlacementDrive.STATUS_OPEN, PlacementDrive.STATUS_UPCOMING],
    ).order_by("application_deadline")

    my_enquiries_qs = Enquiry.objects.filter(student=request.user).select_related(
        "placement_drive"
    )
    announcements_qs = Announcement.objects.filter(is_active=True).select_related(
        "related_drive"
    )

    recent_drives_with_eligibility = [
        {
            "drive": drive,
            "eligibility": drive.check_student_eligibility(profile),
        }
        for drive in available_drives_qs[:5]
    ]

    unread_notifications = Notification.objects.filter(
        recipient=request.user, is_read=False
    ).count()

    metrics = {
        "total_available_drives": available_drives_qs.count(),
        "new_announcements": announcements_qs.count(),
        "total_enquiries": my_enquiries_qs.count(),
        "pending_enquiries": my_enquiries_qs.filter(
            status__in=[Enquiry.STATUS_SUBMITTED, Enquiry.STATUS_UNDER_REVIEW]
        ).count(),
        "resolved_enquiries": my_enquiries_qs.filter(
            status=Enquiry.STATUS_RESOLVED
        ).count(),
        "unread_notifications": unread_notifications,
    }

    return render(
        request,
        "student/dashboard.html",
        {
            "profile": profile,
            "metrics": metrics,
            "recent_drives": recent_drives_with_eligibility,
            "recent_enquiries": my_enquiries_qs[:5],
            "latest_announcements": announcements_qs[:5],
        },
    )


@coordinator_required
def coordinator_dashboard_view(request):
    """T&P Coordinator dashboard with overview metrics and recent enquiries."""
    enquiries_qs = Enquiry.objects.select_related(
        "student", "student__student_profile", "placement_drive"
    )
    drives_qs = PlacementDrive.objects.filter(is_archived=False)

    metrics = {
        "total_students": StudentProfile.objects.count(),
        "total_drives": drives_qs.count(),
        "open_drives": drives_qs.filter(status=PlacementDrive.STATUS_OPEN).count(),
        "total_enquiries": enquiries_qs.count(),
        "new_enquiries": enquiries_qs.filter(status=Enquiry.STATUS_SUBMITTED).count(),
        "under_review_enquiries": enquiries_qs.filter(
            status=Enquiry.STATUS_UNDER_REVIEW
        ).count(),
        "resolved_enquiries": enquiries_qs.filter(
            status=Enquiry.STATUS_RESOLVED
        ).count(),
        "active_announcements": Announcement.objects.filter(is_active=True).count(),
    }

    # Optional inline filter on dashboard enquiry table
    status_filter = request.GET.get("status", "").strip()
    category_filter = request.GET.get("category", "").strip()
    q = request.GET.get("q", "").strip()

    filtered_enquiries = enquiries_qs
    if status_filter:
        filtered_enquiries = filtered_enquiries.filter(status=status_filter)
    if category_filter:
        filtered_enquiries = filtered_enquiries.filter(category=category_filter)
    if q:
        filtered_enquiries = filtered_enquiries.filter(
            Q(enquiry_id__icontains=q)
            | Q(subject__icontains=q)
            | Q(student__first_name__icontains=q)
            | Q(student__last_name__icontains=q)
            | Q(student__student_profile__enrollment_number__icontains=q)
        )

    return render(
        request,
        "coordinator/dashboard.html",
        {
            "metrics": metrics,
            "recent_enquiries": filtered_enquiries[:10],
            "recent_drives": drives_qs.order_by("-created_at")[:5],
            "recent_announcements": Announcement.objects.filter(is_active=True)[:4],
            "status_choices": Enquiry.STATUS_CHOICES,
            "category_choices": Enquiry.CATEGORY_CHOICES,
            "filters": {
                "status": status_filter,
                "category": category_filter,
                "q": q,
            },
        },
    )


@coordinator_required
def coordinator_students_view(request):
    """View, search, and filter all registered students."""
    students = StudentProfile.objects.select_related("user").all()

    q = request.GET.get("q", "").strip()
    branch = request.GET.get("branch", "").strip()
    semester = request.GET.get("semester", "").strip()

    if q:
        students = students.filter(
            Q(enrollment_number__icontains=q)
            | Q(user__first_name__icontains=q)
            | Q(user__last_name__icontains=q)
            | Q(user__email__icontains=q)
        )
    if branch:
        students = students.filter(branch=branch)
    if semester and semester.isdigit():
        students = students.filter(semester=int(semester))

    paginator = Paginator(students, 15)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "coordinator/student_list.html",
        {
            "page_obj": page_obj,
            "branch_choices": BRANCH_CHOICES,
            "filters": {"q": q, "branch": branch, "semester": semester},
        },
    )


@coordinator_required
def coordinator_student_detail_view(request, pk):
    """Inspect and update a student's academic record and view their enquiries."""
    student_profile = get_object_or_404(
        StudentProfile.objects.select_related("user"), pk=pk
    )
    student_enquiries = Enquiry.objects.filter(student=student_profile.user).select_related(
        "placement_drive"
    )

    if request.method == "POST":
        form = CoordinatorStudentEditForm(request.POST, student_profile=student_profile)
        if form.is_valid():
            data = form.cleaned_data
            parts = data["full_name"].strip().split(None, 1)
            first_name = parts[0] if parts else ""
            last_name = parts[1] if len(parts) > 1 else ""

            with transaction.atomic():
                user = student_profile.user
                user.first_name = first_name
                user.last_name = last_name
                user.email = data["email"]
                user.is_active = data["is_active"]
                user.save()

                student_profile.enrollment_number = data["enrollment_number"]
                student_profile.branch = data["branch"]
                student_profile.semester = data["semester"]
                student_profile.cgpa = data["cgpa"]
                student_profile.active_backlogs = data["active_backlogs"] or 0
                student_profile.contact_number = data["contact_number"]
                student_profile.save()

            messages.success(
                request,
                f"Student record for {student_profile.enrollment_number} updated.",
            )
            return redirect("dashboard:coordinator_student_detail", pk=student_profile.pk)
    else:
        form = CoordinatorStudentEditForm(
            student_profile=student_profile,
            initial={
                "full_name": student_profile.user.get_full_name(),
                "email": student_profile.user.email,
                "enrollment_number": student_profile.enrollment_number,
                "branch": student_profile.branch,
                "semester": student_profile.semester,
                "cgpa": student_profile.cgpa,
                "active_backlogs": student_profile.active_backlogs,
                "contact_number": student_profile.contact_number,
                "is_active": student_profile.user.is_active,
            },
        )

    return render(
        request,
        "coordinator/student_detail.html",
        {
            "student_profile": student_profile,
            "form": form,
            "student_enquiries": student_enquiries,
        },
    )


@coordinator_required
def coordinator_reports_view(request):
    """Analytics and summary reports computed from real database aggregations."""
    branch_dict = dict(BRANCH_CHOICES)
    category_dict = dict(Enquiry.CATEGORY_CHOICES)
    status_dict = dict(Enquiry.STATUS_CHOICES)
    drive_status_dict = dict(PlacementDrive.STATUS_CHOICES)

    enquiries_by_category = [
        {
            "label": category_dict.get(row["category"], row["category"]),
            "count": row["total"],
        }
        for row in Enquiry.objects.values("category")
        .annotate(total=Count("id"))
        .order_by("-total")
    ]

    enquiries_by_status = [
        {
            "status": row["status"],
            "label": status_dict.get(row["status"], row["status"]),
            "count": row["total"],
        }
        for row in Enquiry.objects.values("status")
        .annotate(total=Count("id"))
        .order_by("status")
    ]

    students_by_branch = [
        {
            "label": branch_dict.get(row["branch"], row["branch"] or "Unspecified"),
            "count": row["total"],
        }
        for row in StudentProfile.objects.values("branch")
        .annotate(total=Count("id"))
        .order_by("-total")
    ]

    drives_by_status = [
        {
            "label": drive_status_dict.get(row["status"], row["status"]),
            "count": row["total"],
        }
        for row in PlacementDrive.objects.filter(is_archived=False)
        .values("status")
        .annotate(total=Count("id"))
        .order_by("status")
    ]

    top_enquired_drives = (
        PlacementDrive.objects.filter(is_archived=False)
        .annotate(enquiry_count=Count("enquiries"))
        .filter(enquiry_count__gt=0)
        .order_by("-enquiry_count")[:5]
    )

    total_enquiries = Enquiry.objects.count()
    resolved_enquiries = Enquiry.objects.filter(status=Enquiry.STATUS_RESOLVED).count()
    resolution_rate = (
        round((resolved_enquiries / total_enquiries) * 100, 1)
        if total_enquiries > 0
        else 0
    )

    return render(
        request,
        "coordinator/reports.html",
        {
            "total_students": StudentProfile.objects.count(),
            "total_drives": PlacementDrive.objects.filter(is_archived=False).count(),
            "total_enquiries": total_enquiries,
            "resolved_enquiries": resolved_enquiries,
            "resolution_rate": resolution_rate,
            "enquiries_by_category": enquiries_by_category,
            "enquiries_by_status": enquiries_by_status,
            "students_by_branch": students_by_branch,
            "drives_by_status": drives_by_status,
            "top_enquired_drives": top_enquired_drives,
        },
    )
