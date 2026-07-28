from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin

from apps.admin_mixins import AutoCodeAdminMixin
from apps.learning.models import Attendance
from .models import HSKLevel, Student, Course, Class, ClassEnrollment, ClassSession


@admin.register(HSKLevel)
class HSKLevelAdmin(admin.ModelAdmin):
    list_display = ("level", "name")
    search_fields = ("name",)


class ClassEnrollmentInline(admin.TabularInline):
    model = ClassEnrollment
    fields = ("class_obj", "status", "start_date", "entry_session", "approved_by")
    readonly_fields = ("approved_by",)
    autocomplete_fields = ("class_obj",)
    extra = 0


@admin.register(Student)
class StudentAdmin(AutoCodeAdminMixin, SimpleHistoryAdmin):
    list_display = ("code", "full_name", "phone", "status", "join_date")
    search_fields = ("code", "full_name", "phone", "email")
    list_filter = ("status", "join_date")
    autocomplete_fields = ("account",)
    inlines = (ClassEnrollmentInline,)

    def save_formset(self, request, form, formset, change):
        instances = formset.save(commit=False)
        for deleted_object in formset.deleted_objects:
            deleted_object.delete()
        for instance in instances:
            if isinstance(instance, ClassEnrollment) and not instance.approved_by_id:
                instance.approved_by = request.user
            instance.save()
        formset.save_m2m()


@admin.register(Course)
class CourseAdmin(AutoCodeAdminMixin, SimpleHistoryAdmin):
    list_display = ("code", "name", "hsk_level", "total_sessions", "monthly_fee", "status")
    search_fields = ("code", "name")
    list_filter = ("status", "hsk_level")
    autocomplete_fields = ("hsk_level",)


class ClassSessionInline(admin.TabularInline):
    model = ClassSession
    fields = (
        "session_number",
        "study_date",
        "start_time",
        "end_time",
        "planned_teacher",
        "status",
    )
    autocomplete_fields = ("planned_teacher",)
    extra = 0
    max_num = 10


class ClassEnrollmentClassInline(admin.TabularInline):
    model = ClassEnrollment
    fields = ("student", "status", "start_date", "entry_session", "approved_by")
    readonly_fields = ("approved_by",)
    autocomplete_fields = ("student",)
    extra = 0


@admin.register(Class)
class ClassAdmin(AutoCodeAdminMixin, SimpleHistoryAdmin):
    list_display = (
        "code",
        "name",
        "course",
        "main_teacher",
        "schedule_text",
        "get_current_students",
        "status",
    )
    search_fields = ("code", "name")
    list_filter = ("status", "course__hsk_level")
    autocomplete_fields = ("course", "main_teacher")
    inlines = (ClassEnrollmentClassInline, ClassSessionInline)

    @admin.display(description="Sĩ số")
    def get_current_students(self, obj):
        return f"{obj.current_students_count}/{obj.max_students}"

    def save_formset(self, request, form, formset, change):
        instances = formset.save(commit=False)
        for deleted_object in formset.deleted_objects:
            deleted_object.delete()
        for instance in instances:
            if isinstance(instance, ClassEnrollment) and not instance.approved_by_id:
                instance.approved_by = request.user
            instance.save()
        formset.save_m2m()


@admin.register(ClassEnrollment)
class ClassEnrollmentAdmin(SimpleHistoryAdmin):
    list_display = ("student", "class_obj", "status", "enroll_date", "approved_by")
    search_fields = (
        "student__full_name",
        "student__code",
        "class_obj__name",
        "class_obj__code",
    )
    list_filter = ("status", "enroll_date")
    autocomplete_fields = ("student", "class_obj")
    readonly_fields = ("approved_by", "enroll_date", "created_at", "updated_at")

    def save_model(self, request, obj, form, change):
        if not obj.approved_by_id:
            obj.approved_by = request.user
        super().save_model(request, obj, form, change)


class AttendanceInline(admin.TabularInline):
    model = Attendance
    fields = (
        "student",
        "status",
        "late_minutes",
        "joined_at",
        "left_at",
        "reason",
        "teacher_note",
        "updated_by",
    )
    readonly_fields = ("student", "updated_by")
    extra = 0
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(ClassSession)
class ClassSessionAdmin(SimpleHistoryAdmin):
    list_display = (
        "class_obj",
        "session_number",
        "study_date",
        "start_time",
        "status",
        "planned_teacher",
        "actual_teacher",
    )
    search_fields = ("class_obj__name", "class_obj__code")
    list_filter = ("status", "study_date", "class_obj")
    autocomplete_fields = ("class_obj", "planned_teacher", "actual_teacher")
    inlines = (AttendanceInline,)
    actions = ("create_attendance_list",)

    @admin.action(description="Tạo danh sách điểm danh cho buổi đã chọn")
    def create_attendance_list(self, request, queryset):
        created = 0
        for session in queryset.select_related("class_obj"):
            enrollments = session.class_obj.enrollments.filter(status="ACTIVE")
            for enrollment in enrollments.select_related("student"):
                _, was_created = Attendance.objects.get_or_create(
                    session=session,
                    student=enrollment.student,
                    defaults={"updated_by": request.user},
                )
                created += int(was_created)
        self.message_user(request, f"Đã tạo {created} dòng điểm danh mới.")

    def save_formset(self, request, form, formset, change):
        instances = formset.save(commit=False)
        for instance in instances:
            if isinstance(instance, Attendance):
                instance.updated_by = request.user
            instance.save()
        formset.save_m2m()
