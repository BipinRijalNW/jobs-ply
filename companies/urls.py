from django.urls import path

from .views import company_detail, company_list

urlpatterns = [
    path("", company_list, name="company_list"),
    path("<slug:slug>/", company_detail, name="company_detail"),
]
