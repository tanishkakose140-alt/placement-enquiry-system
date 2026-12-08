"""Views for browsing placement drives and coordinator drive management."""

from decimal import Decimal, InvalidOperation
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.models import BRANCH_CHOICES
from accounts.permissions import coordinator_required, is_coordinator, is_student
from .forms import PlacementDriveForm
from .models import PlacementDrive


def drive_list_view(request):
    """Browse, search, filter, and sort active placement drives."""
    drives = PlacementDrive.objects.filter(is_archived=False)

    q = request.GET.get("q", "").strip()
    branch = request.GET.get("branch", "").strip()
    min_cgpa = request.GET.get("min_cgpa", "").strip()
    min_package = request.GET.get("min_package", "").strip()
    status = request.GET.get("status", "").strip()
    sort = request.GET.get("sort", "deadline_asc").strip()

    if q:
        drives = drives.filter(
            Q(company_name__icontains=q)
            | Q(job_role__icontains=q)
            | Q(job_location__icontains=q)
            | Q(required_skills__icontains=q)
        )

    if branch:
        drives = drives.filter(
            Q(all_branches=True)
            | Q(eligible_branches=branch)
            | Q(eligible_branches__startswith=f"{branch},")
            | Q(eligible_branches__endswith=f",{branch}")
            | Q(eligible_branches__contains=f",{branch},")
        )

    if min_cgpa:
        try:
            cgpa_val = Decimal(min_cgpa)
            drives = drives.filter(min_cgpa__lte=cgpa_val)
        except InvalidOperation:
            pass

    if min_package:
        try:
            pkg_val = Decimal(min_package)
            drives = drives.filter(package_ctc__gte=pkg_val)
        except InvalidOperation:
            pass

    if status in {
        PlacementDrive.STATUS_UPCOMING,
        PlacementDrive.STATUS_OPEN,
        PlacementDrive.STATUS_CLOSED,
    }:
        drives = drives.filter(status=status)

    sort_map = {
        "deadline_asc": ("application_deadline", "-created_at"),
        "deadline_desc": ("-application_deadline", "-created_at"),
        "package_desc": ("-package_ctc", "application_deadline"),
        "latest": ("-created_at",),
    }
    drives = drives.order_by(*sort_map.get(sort, ("application_deadline", "-created_at")))

    paginator = Paginator(drives, 9)
    page_obj = paginator.get_page(request.GET.get("page"))

    student_profile = (
        request.user.student_profile if is_student(request.user) else None
    )

    drive_cards = []
    for drive in page_obj:
        eligibility = (
            drive.check_student_eligibility(student_profile)
            if student_profile is not None
            else None
        )
        drive_cards.append({"drive": drive, "eligibility": eligibility})

    return render(
        request,
        "placements/drive_list.html",
        {
            "page_obj": page_obj,
            "drive_cards": drive_cards,
            "branch_choices": BRANCH_CHOICES,
            "status_choices": PlacementDrive.STATUS_CHOICES,
            "filters": {
                "q": q,
                "branch": branch,
                "min_cgpa": min_cgpa,
                "min_package": min_package,
                "status": status,
                "sort": sort,
            },
        },
    )


def drive_detail_view(request, pk):
    """Display complete details and live eligibility check for a placement drive."""
    drive = get_object_or_404(PlacementDrive, pk=pk)
    if drive.is_archived and not is_coordinator(request.user):
        drive = get_object_or_404(PlacementDrive, pk=pk, is_archived=False)

    eligibility = None
    student_profile = None
    if is_student(request.user):
        student_profile = request.user.student_profile
        eligibility = drive.check_student_eligibility(student_profile)

    return render(
        request,
        "placements/drive_detail.html",
        {
            "drive": drive,
            "eligibility": eligibility,
            "student_profile": student_profile,
        },
    )


@coordinator_required
def manage_drives_view(request):
    """Coordinator table to manage, search, and archive/delete placement drives."""
    show_archived = request.GET.get("archived") == "1"
    q = request.GET.get("q", "").strip()
    status = request.GET.get("status", "").strip()

    drives = PlacementDrive.objects.filter(is_archived=show_archived)
    if q:
        drives = drives.filter(
            Q(company_name__icontains=q) | Q(job_role__icontains=q)
        )
    if status:
        drives = drives.filter(status=status)

    drives = drives.order_by("-created_at")
    paginator = Paginator(drives, 12)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "coordinator/manage_drives.html",
        {
            "page_obj": page_obj,
            "show_archived": show_archived,
            "q": q,
            "status": status,
            "status_choices": PlacementDrive.STATUS_CHOICES,
        },
    )


@coordinator_required
def create_drive_view(request):
    """Coordinator view to publish a new placement drive."""
    if request.method == "POST":
        form = PlacementDriveForm(request.POST, request.FILES)
        if form.is_valid():
            drive = form.save(commit=False)
            drive.created_by = request.user
            drive.save()
            messages.success(
                request,
                f"Placement drive for {drive.company_name} ({drive.job_role}) published successfully.",
            )
            return redirect("placements:manage_drives")
    else:
        form = PlacementDriveForm()

    return render(
        request,
        "coordinator/drive_form.html",
        {"form": form, "is_edit": False},
    )


@coordinator_required
def edit_drive_view(request, pk):
    """Coordinator view to edit an existing placement drive."""
    drive = get_object_or_404(PlacementDrive, pk=pk)
    if request.method == "POST":
        form = PlacementDriveForm(request.POST, request.FILES, instance=drive)
        if form.is_valid():
            form.save()
            messages.success(
                request,
                f"Placement drive for {drive.company_name} updated successfully.",
            )
            return redirect("placements:manage_drives")
    else:
        form = PlacementDriveForm(instance=drive)

    return render(
        request,
        "coordinator/drive_form.html",
        {"form": form, "drive": drive, "is_edit": True},
    )


@coordinator_required
@require_POST
def toggle_archive_drive_view(request, pk):
    """Archive or restore a placement drive."""
    drive = get_object_or_404(PlacementDrive, pk=pk)
    drive.is_archived = not drive.is_archived
    drive.save(update_fields=["is_archived", "updated_at"])
    action = "archived" if drive.is_archived else "restored"
    messages.info(request, f"{drive.company_name} placement drive has been {action}.")
    return redirect("placements:manage_drives")


@coordinator_required
@require_POST
def delete_drive_view(request, pk):
    """Permanently delete a placement drive."""
    drive = get_object_or_404(PlacementDrive, pk=pk)
    company = drive.company_name
    drive.delete()
    messages.success(request, f"Placement drive for {company} was permanently deleted.")
    return redirect("placements:manage_drives")
