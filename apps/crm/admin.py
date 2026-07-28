from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin
from apps.admin_mixins import AutoCodeAdminMixin
from .services import convert_lead_to_student
from .models import Lead, ContactHistory, PlacementTest, TrialRegistration

class ContactHistoryInline(admin.StackedInline):
    model = ContactHistory
    extra = 0
    classes = ['collapse']
    exclude = ('contacted_by',)

class PlacementTestInline(admin.StackedInline):
    model = PlacementTest
    extra = 0
    classes = ['collapse']
    exclude = ('tester',)

class TrialRegistrationInline(admin.StackedInline):
    model = TrialRegistration
    extra = 0
    classes = ['collapse']
    autocomplete_fields = ('trial_class', 'recommended_class')

@admin.register(Lead)
class LeadAdmin(AutoCodeAdminMixin, SimpleHistoryAdmin):
    list_display = ['code', 'full_name', 'phone', 'source', 'status', 'owner', 'next_followup', 'created_at']
    list_filter = ['status', 'source', 'owner']
    search_fields = ['full_name', 'phone', 'email', 'code']
    inlines = [ContactHistoryInline, PlacementTestInline, TrialRegistrationInline]
    date_hierarchy = 'created_at'
    actions = ['convert_selected_leads']
    autocomplete_fields = ('owner', 'converted_student')

    def save_model(self, request, obj, form, change):
        if not obj.owner_id:
            obj.owner = request.user
        super().save_model(request, obj, form, change)

    def save_formset(self, request, form, formset, change):
        instances = formset.save(commit=False)
        for deleted_object in formset.deleted_objects:
            deleted_object.delete()
        for instance in instances:
            if isinstance(instance, ContactHistory) and not instance.contacted_by_id:
                instance.contacted_by = request.user
            if isinstance(instance, PlacementTest) and not instance.tester_id:
                instance.tester = request.user
            instance.save()
        formset.save_m2m()

    @admin.action(description='Chuyển lead đã chọn thành học viên')
    def convert_selected_leads(self, request, queryset):
        if not request.user.has_perm('academics.add_student'):
            self.message_user(
                request,
                'Bạn không có quyền tạo học viên.',
                level='error',
            )
            return

        converted = 0
        skipped = 0
        for lead in queryset:
            if lead.status == 'CONVERTED' and lead.converted_student_id:
                skipped += 1
                continue
            convert_lead_to_student(lead, request.user)
            converted += 1

        if converted:
            self.message_user(
                request,
                f'Đã chuyển {converted} lead thành học viên.',
                level='success',
            )
        if skipped:
            self.message_user(
                request,
                f'Bỏ qua {skipped} lead đã được chuyển trước đó.',
                level='warning',
            )

@admin.register(ContactHistory)
class ContactHistoryAdmin(admin.ModelAdmin):
    list_display = ['lead', 'contacted_by', 'contact_type', 'created_at']
    list_filter = ['contact_type', 'contacted_by']
    search_fields = ['lead__full_name', 'lead__phone', 'content']
    date_hierarchy = 'created_at'
    autocomplete_fields = ('lead',)
    exclude = ('contacted_by',)

    def save_model(self, request, obj, form, change):
        if not obj.contacted_by_id:
            obj.contacted_by = request.user
        super().save_model(request, obj, form, change)

@admin.register(PlacementTest)
class PlacementTestAdmin(admin.ModelAdmin):
    list_display = ['lead', 'test_date', 'total_score', 'recommended_level']
    list_filter = ['test_date', 'tester', 'recommended_level']
    search_fields = ['lead__full_name', 'lead__phone']
    date_hierarchy = 'test_date'
    autocomplete_fields = ('lead',)
    exclude = ('tester',)

    def save_model(self, request, obj, form, change):
        if not obj.tester_id:
            obj.tester = request.user
        super().save_model(request, obj, form, change)

@admin.register(TrialRegistration)
class TrialRegistrationAdmin(admin.ModelAdmin):
    list_display = ['lead', 'trial_class', 'trial_date', 'status', 'fit_level']
    list_filter = ['status', 'fit_level', 'trial_class']
    search_fields = ['lead__full_name', 'lead__phone']
    date_hierarchy = 'trial_date'
    autocomplete_fields = ('lead', 'trial_class', 'recommended_class')
