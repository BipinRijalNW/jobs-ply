from django.contrib.auth.views import LogoutView
from django.urls import path

from .views import EmailLoginView, register_employer, register_seeker

urlpatterns = [
    path("login/", EmailLoginView.as_view(), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("register/seeker/", register_seeker, name="register_seeker"),
    path("register/employer/", register_employer, name="register_employer"),
]
