"""Views for student enquiry submission/tracking and coordinator enquiry resolution."""

from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.permissions import (
    coordinator_required,
    get_safe_redirect_url,
    student_required,
)
from notifications.services import (
    notify_enquiry_response,
    notify_enquiry_status_change,
)
from placements.models import PlacementDrive
from .forms import CoordinatorResponseForm, EnquiryCreateForm
from .models import Enquiry, EnquiryResponse, EnquiryStatusHistory


@student_required
def submit_enquiry_view(request):
    """Allow a logged-in student to submit a categorized placement enquiry."""
    initial = {}
    drive_id = request.GET.get("drive")
    if drive_id and drive_id.isdigit():
        drive_obj = PlacementDrive.objects.filter(pk=int(drive_id), is_archived=False).first()
        if drive_obj:
            initial["placement_drive"] = drive_obj

    if request.method == "POST":
        form = EnquiryCreateForm(request.POST, request.FILES)
        if form.is_valid():
            with transaction.atomic():
                enquiry = form.save(commit=False)
                enquiry.student = request.user
                enquiry.status = Enquiry.STATUS_SUBMITTED
                enquiry.save()

                EnquiryStatusHistory.objects.create(
                    enquiry=enquiry,
                    old_status="",
                    new_status=Enquiry.STATUS_SUBMITTED,
                    changed_by=request.user,
                    note="Enquiry submitted by student.",
                )

            messages.success(
                request,
                f"Enquiry {enquiry.enquiry_id} submitted successfully! You can track its status below.",
            )
            return redirect("enquiries:student_enquiry_detail", enquiry_id=enquiry.enquiry_id)
    else:
        form = EnquiryCreateForm(initial=initial)

    return render(request, "enquiries/submit_enquiry.html", {"form": form})


@student_required
def student_enquiry_list_view(request):
    """List only the logged-in student's own enquiries with search and filters."""
    enquiries = Enquiry.objects.filter(student=request.user).select_related("placement_drive")

    q = request.GET.get("q", "").strip()
    category = request.GET.get("category", "").strip()
    status = request.GET.get("status", "").strip()

    if q:
        enquiries = enquiries.filter(
            Q(enquiry_id__icontains=q)
            | Q(subject__icontains=q)
            | Q(question__icontains=q)
            | Q(placement_drive__company_name__icontains=q)
        )
    if category:
        enquiries = enquiries.filter(category=category)
    if status:
        enquiries = enquiries.filter(status=status)

    paginator = Paginator(enquiries, 10)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "enquiries/student_enquiry_list.html",
        {
            "page_obj": page_obj,
            "category_choices": Enquiry.CATEGORY_CHOICES,
            "status_choices": Enquiry.STATUS_CHOICES,
            "filters": {"q": q, "category": category, "status": status},
        },
    )


@student_required
def student_enquiry_detail_view(request, enquiry_id):
    """Show detailed status tracking and responses for a student's own enquiry."""
    enquiry = get_object_or_404(
        Enquiry.objects.select_related("placement_drive", "student"),
        enquiry_id=enquiry_id,
    )
    if enquiry.student != request.user:
        raise PermissionDenied("You are not authorized to view another student's enquiry.")

    responses = enquiry.responses.select_related("responder").all()
    history = enquiry.status_history.select_related("changed_by").all()

    return render(
        request,
        "enquiries/student_enquiry_detail.html",
        {
            "enquiry": enquiry,
            "responses": responses,
            "history": history,
        },
    )


@coordinator_required
def coordinator_enquiry_list_view(request):
    """Coordinator view of all student enquiries with filtering and search."""
    enquiries = Enquiry.objects.select_related(
        "student", "student__student_profile", "placement_drive"
    ).all()

    q = request.GET.get("q", "").strip()
    category = request.GET.get("category", "").strip()
    status = request.GET.get("status", "").strip()

    if q:
        enquiries = enquiries.filter(
            Q(enquiry_id__icontains=q)
            | Q(subject__icontains=q)
            | Q(student__first_name__icontains=q)
            | Q(student__last_name__icontains=q)
            | Q(student__student_profile__enrollment_number__icontains=q)
            | Q(placement_drive__company_name__icontains=q)
        )
    if category:
        enquiries = enquiries.filter(category=category)
    if status:
        enquiries = enquiries.filter(status=status)

    paginator = Paginator(enquiries, 12)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "coordinator/enquiry_list.html",
        {
            "page_obj": page_obj,
            "category_choices": Enquiry.CATEGORY_CHOICES,
            "status_choices": Enquiry.STATUS_CHOICES,
            "filters": {"q": q, "category": category, "status": status},
        },
    )


@coordinator_required
def coordinator_enquiry_detail_view(request, enquiry_id):
    """Coordinator view to inspect an enquiry, respond, and update status."""
    enquiry = get_object_or_404(
        Enquiry.objects.select_related(
            "student", "student__student_profile", "placement_drive"
        ),
        enquiry_id=enquiry_id,
    )

    if request.method == "POST":
        form = CoordinatorResponseForm(request.POST)
        if form.is_valid():
            msg_text = form.cleaned_data["message"].strip()
            new_status = form.cleaned_data["status"]
            old_status = enquiry.status

            with transaction.atomic():
                EnquiryResponse.objects.create(
                    enquiry=enquiry,
                    responder=request.user,
                    message=msg_text,
                )
                enquiry.status = new_status
                enquiry.save()

                if old_status != new_status:
                    EnquiryStatusHistory.objects.create(
                        enquiry=enquiry,
                        old_status=old_status,
                        new_status=new_status,
                        changed_by=request.user,
                        note="Status updated alongside coordinator response.",
                    )

                responder_name = request.user.get_full_name() or request.user.username
                notify_enquiry_response(enquiry, responder_name)
                if old_status != new_status:
                    notify_enquiry_status_change(enquiry, enquiry.get_status_display())

            messages.success(
                request,
                f"Response sent and enquiry {enquiry.enquiry_id} marked as {enquiry.get_status_display()}.",
            )
            return redirect(
                "enquiries:coordinator_enquiry_detail", enquiry_id=enquiry.enquiry_id
            )
    else:
        form = CoordinatorResponseForm()

    responses = enquiry.responses.select_related("responder").all()
    history = enquiry.status_history.select_related("changed_by").all()

    return render(
        request,
        "coordinator/enquiry_detail.html",
        {
            "enquiry": enquiry,
            "form": form,
            "responses": responses,
            "history": history,
            "status_choices": Enquiry.STATUS_CHOICES,
        },
    )


@coordinator_required
@require_POST
def coordinator_update_status_view(request, enquiry_id):
    """Quick POST endpoint for coordinator to change an enquiry's status."""
    enquiry = get_object_or_404(Enquiry, enquiry_id=enquiry_id)
    new_status = request.POST.get("status", "").strip()
    valid_statuses = {choice[0] for choice in Enquiry.STATUS_CHOICES}

    if new_status not in valid_statuses:
        messages.error(request, "Invalid enquiry status selected.")
        return redirect(
            "enquiries:coordinator_enquiry_detail", enquiry_id=enquiry.enquiry_id
        )

    old_status = enquiry.status
    if old_status != new_status:
        with transaction.atomic():
            enquiry.status = new_status
            enquiry.save()
            EnquiryStatusHistory.objects.create(
                enquiry=enquiry,
                old_status=old_status,
                new_status=new_status,
                changed_by=request.user,
                note=f"Status changed to {enquiry.get_status_display()} by coordinator.",
            )
            notify_enquiry_status_change(enquiry, enquiry.get_status_display())
        messages.success(
            request,
            f"Enquiry {enquiry.enquiry_id} status updated to {enquiry.get_status_display()}.",
        )
    else:
        messages.info(request, "Enquiry is already in that status.")

    next_url = get_safe_redirect_url(request, request.POST.get("next"))
    if next_url:
        return redirect(next_url)
    return redirect("enquiries:coordinator_enquiry_detail", enquiry_id=enquiry.enquiry_id)
