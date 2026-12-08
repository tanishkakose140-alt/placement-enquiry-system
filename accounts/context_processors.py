"""Template context processor exposing current user role flags."""

from .permissions import is_coordinator, is_student


def role_context(request):
    user = getattr(request, "user", None)
    return {
        "is_coordinator": is_coordinator(user),
        "is_student": is_student(user),
    }
