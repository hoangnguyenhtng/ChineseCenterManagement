from django.contrib import admin
from django.contrib.humanize.templatetags.humanize import intcomma
from django.utils import timezone

from apps.admin_mixins import AutoCodeAdminMixin
from .models import (
    Discount,
    Invoice,
    InvoiceAdjustment,
    Payment,
    PaymentAllocation,
    Refund,
)


class PaymentAllocationInline(admin.TabularInline):
    """Phân bổ ngay trong lúc ghi nhận thanh toán."""

    model = PaymentAllocation
    fields = ("invoice", "amount")
    autocomplete_fields = ("invoice",)
    extra = 1
    verbose_name = "Hóa đơn được thanh toán"
    verbose_name_plural = "Phân bổ khoản thu vào hóa đơn"


class InvoicePaymentInline(admin.TabularInline):
    """Chỉ hiển thị lịch sử thu tiền trên hóa đơn, không nhập trùng tại đây."""

    model = PaymentAllocation
    fields = ("payment", "amount", "created_at")
    readonly_fields = ("payment", "amount", "created_at")
    extra = 0
    can_delete = False
    verbose_name_plural = "Các khoản thanh toán đã phân bổ"

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Invoice)
class InvoiceAdmin(AutoCodeAdminMixin, admin.ModelAdmin):
    list_display = (
        "code",
        "student",
        "period",
        "formatted_amount_due",
        "formatted_amount_paid",
        "formatted_balance",
        "status",
        "due_date",
    )
    list_filter = ("status", "period", "due_date")
    search_fields = ("code", "student__full_name", "student__phone", "student__code")
    autocomplete_fields = ("student", "enrollment", "class_obj")
    readonly_fields = (
        "generated_code",
        "amount_due",
        "amount_paid",
        "balance",
        "status",
        "created_by",
        "created_at",
        "updated_at",
    )
    fieldsets = (
        (
            "Thông tin hóa đơn",
            {
                "fields": (
                    "generated_code",
                    "student",
                    "enrollment",
                    "class_obj",
                    "period",
                    "due_date",
                )
            },
        ),
        (
            "Số tiền",
            {
                "fields": (
                    "original_amount",
                    "discount_amount",
                    "adjustment_amount",
                    "amount_due",
                    "amount_paid",
                    "balance",
                ),
                "description": (
                    "Số phải trả và công nợ được hệ thống tự tính. "
                    "Công thức: số gốc - giảm giá + điều chỉnh."
                ),
            },
        ),
        (
            "Thông tin bổ sung",
            {
                "fields": ("description", "note", "status"),
                "classes": ("collapse",),
            },
        ),
        (
            "Nhật ký hệ thống",
            {
                "fields": ("created_by", "created_at", "updated_at"),
                "classes": ("collapse",),
            },
        ),
    )
    inlines = (InvoicePaymentInline,)
    actions = ("mark_cancelled", "mark_waived")

    def save_model(self, request, obj, form, change):
        if not obj.created_by_id:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)

    @admin.action(description="Đánh dấu hóa đơn đã hủy")
    def mark_cancelled(self, request, queryset):
        updated = queryset.exclude(status="PAID").update(status="CANCELLED")
        self.message_user(request, f"Đã hủy {updated} hóa đơn chưa thanh toán.")

    @admin.action(description="Đánh dấu hóa đơn được miễn")
    def mark_waived(self, request, queryset):
        updated = queryset.exclude(status="PAID").update(status="WAIVED", balance=0)
        self.message_user(request, f"Đã miễn {updated} hóa đơn chưa thanh toán.")

    @admin.display(description="Số phải trả (VNĐ)", ordering="amount_due")
    def formatted_amount_due(self, obj):
        return intcomma(obj.amount_due or 0)

    @admin.display(description="Đã thanh toán (VNĐ)", ordering="amount_paid")
    def formatted_amount_paid(self, obj):
        return intcomma(obj.amount_paid or 0)

    @admin.display(description="Còn nợ (VNĐ)", ordering="balance")
    def formatted_balance(self, obj):
        return intcomma(obj.balance or 0)


@admin.register(InvoiceAdjustment)
class InvoiceAdjustmentAdmin(admin.ModelAdmin):
    list_display = ("invoice", "adjustment_type", "amount", "approved_by", "created_at")
    list_filter = ("adjustment_type", "created_at")
    search_fields = ("invoice__code", "invoice__student__full_name", "reason")
    autocomplete_fields = ("invoice", "approved_by")


@admin.register(Payment)
class PaymentAdmin(AutoCodeAdminMixin, admin.ModelAdmin):
    list_display = (
        "code",
        "student",
        "formatted_amount",
        "method",
        "paid_at",
        "status",
        "confirmed_by",
    )
    list_filter = ("status", "method", "paid_at")
    search_fields = (
        "code",
        "student__full_name",
        "student__phone",
        "student__code",
        "bank_ref",
    )
    autocomplete_fields = ("student",)
    readonly_fields = (
        "generated_code",
        "confirmed_by",
        "confirmed_at",
        "created_by",
        "created_at",
        "updated_at",
    )
    fieldsets = (
        (
            "Ghi nhận khoản thu",
            {
                "fields": (
                    "generated_code",
                    "student",
                    "amount",
                    "paid_at",
                    "method",
                    "status",
                )
            },
        ),
        (
            "Đối soát",
            {
                "fields": ("bank_ref", "proof_document", "confirmed_by", "confirmed_at"),
            },
        ),
        (
            "Ghi chú và nhật ký",
            {
                "fields": ("note", "created_by", "created_at", "updated_at"),
                "classes": ("collapse",),
            },
        ),
    )
    inlines = (PaymentAllocationInline,)

    def save_model(self, request, obj, form, change):
        if not obj.created_by_id:
            obj.created_by = request.user
        if obj.status == "CONFIRMED":
            if not obj.confirmed_by_id:
                obj.confirmed_by = request.user
            if not obj.confirmed_at:
                obj.confirmed_at = timezone.now()
        super().save_model(request, obj, form, change)

    @admin.display(description="Số tiền (VNĐ)", ordering="amount")
    def formatted_amount(self, obj):
        return intcomma(obj.amount or 0)


@admin.register(PaymentAllocation)
class PaymentAllocationAdmin(admin.ModelAdmin):
    list_display = ("payment", "invoice", "formatted_amount", "created_at")
    search_fields = (
        "payment__code",
        "invoice__code",
        "payment__student__full_name",
    )
    autocomplete_fields = ("payment", "invoice")

    @admin.display(description="Số tiền phân bổ", ordering="amount")
    def formatted_amount(self, obj):
        return intcomma(obj.amount or 0)


@admin.register(Discount)
class DiscountAdmin(admin.ModelAdmin):
    list_display = ("student", "discount_type", "formatted_amount", "status", "approved_by")
    list_filter = ("status", "discount_type")
    search_fields = ("student__full_name", "student__code", "reason")
    autocomplete_fields = ("student", "invoice", "approved_by")

    @admin.display(description="Số tiền giảm", ordering="amount")
    def formatted_amount(self, obj):
        return intcomma(obj.amount or 0)


@admin.register(Refund)
class RefundAdmin(AutoCodeAdminMixin, admin.ModelAdmin):
    list_display = ("code", "student", "formatted_amount", "reason", "status", "approved_by")
    list_filter = ("status",)
    search_fields = ("code", "student__full_name", "student__phone", "student__code")
    autocomplete_fields = (
        "student",
        "invoice",
        "original_payment",
        "approved_by",
        "processed_by",
    )

    @admin.display(description="Số tiền hoàn", ordering="amount")
    def formatted_amount(self, obj):
        return intcomma(obj.amount or 0)
