"""URL routing for dashboard app."""

from django.urls import path
from . import views

app_name = "dashboard"

urlpatterns = [
    path("", views.home_view, name="home"),
    path("dashboard/", views.post_login_redirect_view, name="post_login_redirect"),
    path("dashboard/student/", views.student_dashboard_view, name="student_dashboard"),
    path(
        "dashboard/coordinator/",
        views.coordinator_dashboard_view,
        name="coordinator_dashboard",
    ),
    path(
        "dashboard/coordinator/students/",
        views.coordinator_students_view,
        name="coordinator_students",
    ),
    path(
        "dashboard/coordinator/students/<int:pk>/",
        views.coordinator_student_detail_view,
        name="coordinator_student_detail",
    ),
    path(
        "dashboard/coordinator/reports/",
        views.coordinator_reports_view,
        name="coordinator_reports",
    ),
]
