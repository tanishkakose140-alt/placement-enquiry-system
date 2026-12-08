"""URL routing for placements app."""

from django.urls import path
from . import views

app_name = "placements"

urlpatterns = [
    path("", views.drive_list_view, name="drive_list"),
    path("<int:pk>/", views.drive_detail_view, name="drive_detail"),
    path("manage/", views.manage_drives_view, name="manage_drives"),
    path("manage/create/", views.create_drive_view, name="create_drive"),
    path("manage/<int:pk>/edit/", views.edit_drive_view, name="edit_drive"),
    path(
        "manage/<int:pk>/archive/",
        views.toggle_archive_drive_view,
        name="toggle_archive_drive",
    ),
    path("manage/<int:pk>/delete/", views.delete_drive_view, name="delete_drive"),
]
