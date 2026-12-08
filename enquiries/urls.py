"""URL routing for enquiries app."""

from django.urls import path
from . import views

app_name = "enquiries"

urlpatterns = [
    path("submit/", views.submit_enquiry_view, name="submit_enquiry"),
    path("my/", views.student_enquiry_list_view, name="student_enquiry_list"),
    path("my/<str:enquiry_id>/", views.student_enquiry_detail_view, name="student_enquiry_detail"),
    path("manage/", views.coordinator_enquiry_list_view, name="coordinator_enquiry_list"),
    path(
        "manage/<str:enquiry_id>/",
        views.coordinator_enquiry_detail_view,
        name="coordinator_enquiry_detail",
    ),
    path(
        "manage/<str:enquiry_id>/status/",
        views.coordinator_update_status_view,
        name="coordinator_update_status",
    ),
]
