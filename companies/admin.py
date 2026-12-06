from django.contrib import admin

from .models import Company


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ("name", "user", "location", "industry", "created_at")
    search_fields = ("name", "user__email", "location", "industry")
    prepopulated_fields = {"slug": ("name",)}
