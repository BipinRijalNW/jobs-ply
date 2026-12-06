from django.urls import path

from .views import (
    application_detail,
    applicants,
    dashboard,
    download_resume,
    employer_application_detail,
    employer_dashboard,
    my_applications,
    saved_jobs,
    seeker_dashboard,
    update_notes,
    update_status,
    withdraw_application,
    remove_saved_job,
)

urlpatterns = [
    path("dashboard/", dashboard, name="dashboard"),
    path("me/", seeker_dashboard, name="seeker_dashboard"),
    path("me/applications/", my_applications, name="my_applications"),
    path("me/applications/<int:pk>/", application_detail, name="application_detail"),
    path(
        "me/applications/<int:pk>/withdraw/",
        withdraw_application,
        name="withdraw_application",
    ),
    path("me/saved/", saved_jobs, name="saved_jobs"),
    path("me/saved/<int:pk>/remove/", remove_saved_job, name="remove_saved_job"),
    path("applications/<int:pk>/resume/", download_resume, name="download_resume"),
    path("employer/", employer_dashboard, name="employer_dashboard"),
    path("employer/jobs/<slug:slug>/applicants/", applicants, name="applicants"),
    path(
        "employer/applications/<int:pk>/",
        employer_application_detail,
        name="employer_application_detail",
    ),
    path(
        "employer/applications/<int:pk>/status/",
        update_status,
        name="update_status",
    ),
    path(
        "employer/applications/<int:pk>/notes/",
        update_notes,
        name="update_notes",
    ),
]
