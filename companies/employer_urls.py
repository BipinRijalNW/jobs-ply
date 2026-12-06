from django.urls import path

from .views import company_edit

urlpatterns = [
    path("", company_edit, name="employer_company"),
]
