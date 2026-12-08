"""Views for authentication, registration, and student profile management."""

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.models import Group, User
from django.db import transaction
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from .forms import PortalLoginForm, StudentProfileUpdateForm, StudentRegistrationForm
from .models import StudentProfile
from .permissions import (
    STUDENT_GROUP_NAME,
    get_safe_redirect_url,
    is_coordinator,
    student_required,
)


def _split_full_name(full_name):
    parts = full_name.strip().split(None, 1)
    first_name = parts[0] if parts else ""
    last_name = parts[1] if len(parts) > 1 else ""
    return first_name, last_name


def student_register_view(request):
    """Handle new student registration."""
    if request.user.is_authenticated:
        if is_coordinator(request.user):
            return redirect("dashboard:coordinator_dashboard")
        return redirect("dashboard:student_dashboard")

    if request.method == "POST":
        form = StudentRegistrationForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            first_name, last_name = _split_full_name(data["full_name"])
            with transaction.atomic():
                user = User.objects.create_user(
                    username=data["enrollment_number"],
                    email=data["email"],
                    password=data["password"],
                    first_name=first_name,
                    last_name=last_name,
                )
                student_group, _ = Group.objects.get_or_create(name=STUDENT_GROUP_NAME)
                user.groups.add(student_group)

                StudentProfile.objects.create(
                    user=user,
                    enrollment_number=data["enrollment_number"],
                    branch=data["branch"],
                    semester=data["semester"],
                    cgpa=data["cgpa"],
                    active_backlogs=data.get("active_backlogs") or 0,
                    contact_number=data["contact_number"],
                )

            messages.success(
                request,
                "Registration successful! You can now log in with your college email and password.",
            )
            return redirect("accounts:student_login")
    else:
        form = StudentRegistrationForm()

    return render(request, "accounts/register.html", {"form": form})


def student_login_view(request):
    """Log in view for students (redirects coordinators to their own dashboard)."""
    if request.user.is_authenticated:
        if is_coordinator(request.user):
            return redirect("dashboard:coordinator_dashboard")
        return redirect("dashboard:student_dashboard")

    if request.method == "POST":
        form = PortalLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            if is_coordinator(user):
                messages.info(
                    request,
                    f"Welcome back, {user.get_full_name() or user.username}. Redirected to Coordinator Dashboard.",
                )
                return redirect("dashboard:coordinator_dashboard")
            messages.success(
                request,
                f"Welcome back, {user.get_full_name() or user.username}!",
            )
            next_url = get_safe_redirect_url(
                request, request.GET.get("next") or request.POST.get("next")
            )
            if next_url:
                return redirect(next_url)
            return redirect("dashboard:student_dashboard")
        else:
            messages.error(request, "Invalid email/username or password.")
    else:
        form = PortalLoginForm(request)

    return render(request, "accounts/student_login.html", {"form": form})


def coordinator_login_view(request):
    """Dedicated login page for Training & Placement Coordinators."""
    if request.user.is_authenticated:
        if is_coordinator(request.user):
            return redirect("dashboard:coordinator_dashboard")
        messages.warning(
            request,
            "You are signed in as a student. Coordinator access is restricted.",
        )
        return redirect("dashboard:student_dashboard")

    if request.method == "POST":
        form = PortalLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            if not is_coordinator(user):
                messages.error(
                    request,
                    "Access denied. This account does not have T&P Coordinator permissions.",
                )
            else:
                login(request, user)
                messages.success(
                    request,
                    f"Coordinator login successful. Welcome, {user.get_full_name() or user.username}!",
                )
                next_url = get_safe_redirect_url(
                    request, request.GET.get("next") or request.POST.get("next")
                )
                if next_url:
                    return redirect(next_url)
                return redirect("dashboard:coordinator_dashboard")
        else:
            messages.error(request, "Invalid coordinator credentials.")
    else:
        form = PortalLoginForm(request)

    return render(request, "accounts/coordinator_login.html", {"form": form})


@require_POST
def logout_view(request):
    """Log out the current user safely via POST."""
    logout(request)
    messages.info(request, "You have been logged out securely.")
    return redirect("dashboard:home")


@student_required
def student_profile_view(request):
    """Display and update the logged-in student's profile (enrollment number is read-only)."""
    profile = request.user.student_profile

    if request.method == "POST":
        form = StudentProfileUpdateForm(request.POST, user=request.user)
        if form.is_valid():
            data = form.cleaned_data
            first_name, last_name = _split_full_name(data["full_name"])
            request.user.first_name = first_name
            request.user.last_name = last_name
            request.user.email = data["email"]
            request.user.save()

            profile.branch = data["branch"]
            profile.semester = data["semester"]
            profile.cgpa = data["cgpa"]
            profile.active_backlogs = data["active_backlogs"]
            profile.contact_number = data["contact_number"]
            profile.save()

            messages.success(request, "Your profile has been updated successfully.")
            return redirect("accounts:student_profile")
    else:
        form = StudentProfileUpdateForm(
            user=request.user,
            initial={
                "full_name": request.user.get_full_name(),
                "email": request.user.email,
                "branch": profile.branch,
                "semester": profile.semester,
                "cgpa": profile.cgpa,
                "active_backlogs": profile.active_backlogs,
                "contact_number": profile.contact_number,
            },
        )

    return render(
        request,
        "student/profile.html",
        {
            "form": form,
            "profile": profile,
        },
    )
