from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin

from .models import Attendance, LearningProgress


@admin.register(Attendance)
class AttendanceAdmin(SimpleHistoryAdmin):
    list_display = ("session", "student", "status", "late_minutes", "teacher_note")
    list_filter = ("status", "session__class_obj", "session__study_date")
    search_fields = ("student__full_name", "student__code", "session__class_obj__name")
    autocomplete_fields = ("session", "student")
    readonly_fields = ("updated_by",)

    def save_model(self, request, obj, form, change):
        obj.updated_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(LearningProgress)
class LearningProgressAdmin(SimpleHistoryAdmin):
    list_display = (
        "student",
        "enrollment",
        "period_type",
        "period_label",
        "overall_score",
        "attendance_rate",
    )
    list_filter = ("period_type",)
    search_fields = ("student__full_name", "student__code", "period_label")
    autocomplete_fields = ("student", "enrollment")
    readonly_fields = ("evaluated_by",)

    def save_model(self, request, obj, form, change):
        if not obj.evaluated_by_id:
            obj.evaluated_by = request.user
        super().save_model(request, obj, form, change)
