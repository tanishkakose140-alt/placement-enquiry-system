"""Views for viewing and managing placement announcements."""

from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.permissions import coordinator_required
from notifications.services import notify_students_of_announcement
from .forms import AnnouncementForm
from .models import Announcement


def announcement_list_view(request):
    """Display active placement announcements with category and keyword filters."""
    announcements = Announcement.objects.filter(is_active=True).select_related(
        "related_drive", "published_by"
    )

    q = request.GET.get("q", "").strip()
    category = request.GET.get("category", "").strip()

    if q:
        announcements = announcements.filter(
            Q(title__icontains=q) | Q(content__icontains=q)
        )
    if category:
        announcements = announcements.filter(category=category)

    paginator = Paginator(announcements, 10)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "announcements/announcement_list.html",
        {
            "page_obj": page_obj,
            "category_choices": Announcement.CATEGORY_CHOICES,
            "filters": {"q": q, "category": category},
        },
    )


@coordinator_required
def manage_announcements_view(request):
    """Coordinator list of all announcements (active and inactive)."""
    announcements = Announcement.objects.select_related(
        "related_drive", "published_by"
    ).all()
    paginator = Paginator(announcements, 12)
    page_obj = paginator.get_page(request.GET.get("page"))
    return render(
        request,
        "coordinator/manage_announcements.html",
        {"page_obj": page_obj},
    )


@coordinator_required
def create_announcement_view(request):
    """Coordinator view to publish a new placement announcement."""
    if request.method == "POST":
        form = AnnouncementForm(request.POST)
        if form.is_valid():
            announcement = form.save(commit=False)
            announcement.published_by = request.user
            announcement.save()
            notify_students_of_announcement(announcement)
            messages.success(request, "Announcement published successfully.")
            return redirect("announcements:manage_announcements")
    else:
        form = AnnouncementForm()

    return render(
        request,
        "coordinator/announcement_form.html",
        {"form": form, "is_edit": False},
    )


@coordinator_required
def edit_announcement_view(request, pk):
    """Coordinator view to update an announcement."""
    announcement = get_object_or_404(Announcement, pk=pk)
    if request.method == "POST":
        form = AnnouncementForm(request.POST, instance=announcement)
        if form.is_valid():
            form.save()
            messages.success(request, "Announcement updated successfully.")
            return redirect("announcements:manage_announcements")
    else:
        form = AnnouncementForm(instance=announcement)

    return render(
        request,
        "coordinator/announcement_form.html",
        {"form": form, "announcement": announcement, "is_edit": True},
    )


@coordinator_required
@require_POST
def delete_announcement_view(request, pk):
    """Coordinator view to delete an announcement."""
    announcement = get_object_or_404(Announcement, pk=pk)
    announcement.delete()
    messages.success(request, "Announcement deleted.")
    return redirect("announcements:manage_announcements")
