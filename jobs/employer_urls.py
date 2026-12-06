from django.urls import path

from .views import (
    employer_job_close,
    employer_job_create,
    employer_job_edit,
    employer_job_list,
    employer_job_preview,
    employer_job_publish,
)

urlpatterns = [
    path("", employer_job_list, name="employer_job_list"),
    path("new/", employer_job_create, name="employer_job_create"),
    path("<slug:slug>/edit/", employer_job_edit, name="employer_job_edit"),
    path("<slug:slug>/preview/", employer_job_preview, name="employer_job_preview"),
    path("<slug:slug>/publish/", employer_job_publish, name="employer_job_publish"),
    path("<slug:slug>/close/", employer_job_close, name="employer_job_close"),
]
