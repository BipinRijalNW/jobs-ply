from django.urls import path

from .views import profile, resume

urlpatterns = [
    path("me/profile/", profile, name="profile"),
    path("me/resume/", resume, name="resume"),
]
