from django.urls import path

from .views import apply_to_job, job_detail, job_list, toggle_save

urlpatterns = [
    path("", job_list, name="job_list"),
    path("<slug:slug>/", job_detail, name="job_detail"),
    path("<slug:slug>/apply/", apply_to_job, name="apply"),
    path("<slug:slug>/save/", toggle_save, name="toggle_save"),
]
