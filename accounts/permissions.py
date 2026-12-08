"""Role-based access control helpers and decorators."""

from functools import wraps
from django.contrib import messages
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme


COORDINATOR_GROUP_NAME = "Coordinator"
STUDENT_GROUP_NAME = "Student"


def is_coordinator(user):
    """Return True if the authenticated user belongs to the Coordinator role."""
    if not user or not user.is_authenticated:
        return False
    return (
        user.is_superuser
        or user.is_staff
        or user.groups.filter(name=COORDINATOR_GROUP_NAME).exists()
    )


def is_student(user):
    """Return True if the authenticated user is a registered student."""
    if not user or not user.is_authenticated:
        return False
    if is_coordinator(user):
        return False
    return hasattr(user, "student_profile")


def coordinator_required(view_func):
    """Restrict view access strictly to T&P Coordinators / Admins."""

    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.info(request, "Please log in with a Coordinator account to continue.")
            return redirect_to_login(
                request.get_full_path(), login_url=reverse("accounts:coordinator_login")
            )
        if not is_coordinator(request.user):
            raise PermissionDenied("Coordinator access is required for this page.")
        return view_func(request, *args, **kwargs)

    return _wrapped


def student_required(view_func):
    """Restrict view access strictly to logged-in Students."""

    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.info(request, "Please log in with your Student account to continue.")
            return redirect_to_login(
                request.get_full_path(), login_url=reverse("accounts:student_login")
            )
        if not is_student(request.user):
            raise PermissionDenied("Student account access is required for this page.")
        return view_func(request, *args, **kwargs)

    return _wrapped


def get_safe_redirect_url(request, target_url):
    """Return target_url only if it points safely to the same host."""
    if target_url and url_has_allowed_host_and_scheme(
        url=target_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return target_url
    return None
