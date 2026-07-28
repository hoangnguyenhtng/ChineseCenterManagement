from django.contrib import admin

from .models import Document


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "owner_type",
        "owner_id",
        "category",
        "file_name",
        "file_size",
        "uploaded_by",
        "created_at",
    )
    list_filter = ("category", "owner_type", "created_at")
    search_fields = ("title", "file_name")
    readonly_fields = (
        "file_name",
        "mime_type",
        "file_size",
        "uploaded_by",
        "created_at",
        "updated_at",
    )
    fieldsets = (
        (
            "Tài liệu",
            {"fields": ("title", "category", "file", "note")},
        ),
        (
            "Gắn với hồ sơ",
            {
                "fields": ("owner_type", "owner_id"),
                "description": "Chọn loại hồ sơ và nhập ID của hồ sơ cần gắn tài liệu.",
            },
        ),
        (
            "Thông tin tự động",
            {
                "fields": (
                    "file_name",
                    "mime_type",
                    "file_size",
                    "uploaded_by",
                    "created_at",
                    "updated_at",
                ),
                "classes": ("collapse",),
            },
        ),
    )

    def save_model(self, request, obj, form, change):
        if not obj.uploaded_by_id:
            obj.uploaded_by = request.user
        super().save_model(request, obj, form, change)
