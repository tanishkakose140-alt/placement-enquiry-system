"""URL routing for announcements app."""

from django.urls import path
from . import views

app_name = "announcements"

urlpatterns = [
    path("", views.announcement_list_view, name="announcement_list"),
    path("manage/", views.manage_announcements_view, name="manage_announcements"),
    path("manage/create/", views.create_announcement_view, name="create_announcement"),
    path("manage/<int:pk>/edit/", views.edit_announcement_view, name="edit_announcement"),
    path(
        "manage/<int:pk>/delete/",
        views.delete_announcement_view,
        name="delete_announcement",
    ),
]
