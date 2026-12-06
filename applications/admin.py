from django.contrib import admin

from .models import Application, ApplicationEvent, SavedJob


class ApplicationEventInline(admin.TabularInline):
    model = ApplicationEvent
    extra = 0
    readonly_fields = ("from_status", "to_status", "note", "actor", "created_at")
    can_delete = False


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ("applicant", "job", "status", "applied_at", "updated_at")
    list_filter = ("status", "applied_at")
    search_fields = ("applicant__email", "job__title", "job__company__name")
    readonly_fields = ("applied_at", "updated_at", "withdrawn_at")
    inlines = [ApplicationEventInline]


@admin.register(ApplicationEvent)
class ApplicationEventAdmin(admin.ModelAdmin):
    list_display = ("application", "from_status", "to_status", "actor", "created_at")
    list_filter = ("to_status", "created_at")
    search_fields = ("application__applicant__email", "application__job__title", "note")


@admin.register(SavedJob)
class SavedJobAdmin(admin.ModelAdmin):
    list_display = ("user", "job", "created_at")
    search_fields = ("user__email", "job__title")
