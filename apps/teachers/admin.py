from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin

from apps.admin_mixins import AutoCodeAdminMixin
from .models import Teacher, TeacherAvailability, TeacherAssignment, TeacherTimesheet


class TeacherAvailabilityInline(admin.TabularInline):
    model = TeacherAvailability
    fields = ("day_of_week", "start_time", "end_time", "is_available")
    extra = 1


class TeacherAssignmentInline(admin.TabularInline):
    model = TeacherAssignment
    fields = (
        "class_obj",
        "role",
        "start_date",
        "end_date",
        "rate_snapshot",
        "status",
        "approved_by",
    )
    readonly_fields = ("rate_snapshot", "approved_by")
    autocomplete_fields = ("class_obj",)
    extra = 0


@admin.register(Teacher)
class TeacherAdmin(AutoCodeAdminMixin, SimpleHistoryAdmin):
    list_display = ("code", "full_name", "phone", "teaching_levels", "status")
    search_fields = ("code", "full_name", "phone", "email")
    list_filter = ("status", "nationality")
    autocomplete_fields = ("account",)
    inlines = (TeacherAvailabilityInline, TeacherAssignmentInline)

    def save_formset(self, request, form, formset, change):
        instances = formset.save(commit=False)
        for deleted_object in formset.deleted_objects:
            deleted_object.delete()
        for instance in instances:
            if isinstance(instance, TeacherAssignment):
                if instance.status == "CONFIRMED" and not instance.approved_by_id:
                    instance.approved_by = request.user
            instance.save()
        formset.save_m2m()


@admin.register(TeacherAvailability)
class TeacherAvailabilityAdmin(admin.ModelAdmin):
    list_display = ("teacher", "day_of_week", "start_time", "end_time", "is_available")
    list_filter = ("day_of_week", "is_available")
    search_fields = ("teacher__full_name", "teacher__code")
    autocomplete_fields = ("teacher",)


@admin.register(TeacherAssignment)
class TeacherAssignmentAdmin(SimpleHistoryAdmin):
    list_display = ("teacher", "class_obj", "role", "start_date", "status")
    list_filter = ("status", "role", "start_date")
    search_fields = ("teacher__full_name", "class_obj__code", "class_obj__name")
    autocomplete_fields = ("teacher", "class_obj")
    readonly_fields = ("rate_snapshot", "responded_at", "approved_by")

    def save_model(self, request, obj, form, change):
        if obj.status == "CONFIRMED" and not obj.approved_by_id:
            obj.approved_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(TeacherTimesheet)
class TeacherTimesheetAdmin(admin.ModelAdmin):
    list_display = ("teacher", "period", "total_actual_sessions", "total_amount", "status")
    list_filter = ("status", "period")
    search_fields = ("teacher__full_name", "teacher__code")
    autocomplete_fields = ("teacher",)
    readonly_fields = ("confirmed_by",)

    def save_model(self, request, obj, form, change):
        if obj.status == "CONFIRMED" and not obj.confirmed_by_id:
            obj.confirmed_by = request.user
        super().save_model(request, obj, form, change)
