from django.contrib import admin

from .models import Job


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "company",
        "location",
        "employment_type",
        "status",
        "published_at",
        "expires_at",
    )
    list_filter = ("status", "employment_type", "remote_type", "category", "currency")
    search_fields = ("title", "company__name", "location", "description")
    prepopulated_fields = {"slug": ("title",)}
    date_hierarchy = "created_at"
