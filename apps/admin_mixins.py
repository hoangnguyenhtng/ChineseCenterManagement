from django.contrib import admin


class AutoCodeAdminMixin:
    """Hiển thị mã hệ thống ở dạng chỉ đọc trên form Admin."""

    readonly_fields = ("generated_code",)

    @admin.display(description="Mã hệ thống")
    def generated_code(self, obj):
        if obj and obj.code:
            return obj.code
        return "Tự động tạo sau khi lưu"
