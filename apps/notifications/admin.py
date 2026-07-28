from django.contrib import admin
from apps.admin_mixins import AutoCodeAdminMixin
from .models import NotificationTemplate, Notification

@admin.register(NotificationTemplate)
class NotificationTemplateAdmin(AutoCodeAdminMixin, admin.ModelAdmin):
    list_display = ('code', 'name', 'channel', 'is_active')
    list_filter = ('channel', 'is_active')
    search_fields = ('code', 'name')

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('recipient', 'title', 'notification_type', 'is_read', 'created_at')
    list_filter = ('notification_type', 'is_read', 'created_at')
    search_fields = ('recipient__username', 'title', 'message')
    raw_id_fields = ['recipient']
