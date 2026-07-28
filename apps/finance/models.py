from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db.models import Sum
from django.utils import timezone
from simple_history.models import HistoricalRecords
from apps.code_generator import generate_code

class Invoice(models.Model):
    STATUS_CHOICES = [
        ('NOT_DUE', 'Chưa đến hạn'),
        ('DUE', 'Đến hạn'),
        ('PARTIAL', 'Thanh toán một phần'),
        ('PAID', 'Đã thanh toán'),
        ('OVERDUE', 'Quá hạn'),
        ('WAIVED', 'Miễn giảm'),
        ('CANCELLED', 'Đã hủy'),
        ('REFUNDED', 'Đã hoàn tiền'),
    ]

    code = models.CharField(max_length=30, unique=True, blank=True, editable=False, verbose_name='Mã hóa đơn', help_text='Tự động tạo khi lưu.')
    student = models.ForeignKey('academics.Student', on_delete=models.CASCADE, related_name='invoices', verbose_name='Học viên')
    enrollment = models.ForeignKey('academics.ClassEnrollment', on_delete=models.SET_NULL, null=True, blank=True, verbose_name='Đăng ký lớp')
    class_obj = models.ForeignKey('academics.Class', on_delete=models.SET_NULL, null=True, blank=True, verbose_name='Lớp học')
    period = models.CharField(max_length=7, verbose_name='Kỳ thanh toán', help_text='YYYY-MM')
    original_amount = models.DecimalField(max_digits=12, decimal_places=0, verbose_name='Số tiền gốc (VNĐ)')
    discount_amount = models.DecimalField(max_digits=12, decimal_places=0, default=0, verbose_name='Giảm giá (VNĐ)')
    adjustment_amount = models.DecimalField(max_digits=12, decimal_places=0, default=0, verbose_name='Điều chỉnh (VNĐ)')
    amount_due = models.DecimalField(max_digits=12, decimal_places=0, default=0, verbose_name='Số phải trả (VNĐ)')
    amount_paid = models.DecimalField(max_digits=12, decimal_places=0, default=0, verbose_name='Đã thanh toán (VNĐ)')
    balance = models.DecimalField(max_digits=12, decimal_places=0, default=0, verbose_name='Còn nợ (VNĐ)')
    due_date = models.DateField(verbose_name='Hạn thanh toán')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='NOT_DUE', verbose_name='Trạng thái')
    description = models.TextField(blank=True, verbose_name='Mô tả')
    note = models.TextField(blank=True, verbose_name='Ghi chú')
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='created_invoices', verbose_name='Người tạo')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Ngày tạo')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Ngày cập nhật')

    history = HistoricalRecords()

    class Meta:
        verbose_name = 'Hóa đơn'
        verbose_name_plural = 'Hóa đơn'
        ordering = ['-period', '-created_at']

    def __str__(self):
        return f"{self.code}"

    def save(self, *args, **kwargs):
        if not self.code:
            self.code = generate_code(Invoice, 'HD', date_scoped=True)
        self.amount_due = max(
            self.original_amount - self.discount_amount + self.adjustment_amount,
            0,
        )
        self.balance = max(self.amount_due - self.amount_paid, 0)
        if self.status not in {'WAIVED', 'CANCELLED', 'REFUNDED'}:
            if self.balance == 0:
                self.status = 'PAID'
            elif self.amount_paid > 0:
                self.status = 'PARTIAL'
            elif self.due_date < timezone.localdate():
                self.status = 'OVERDUE'
            elif self.due_date == timezone.localdate():
                self.status = 'DUE'
            else:
                self.status = 'NOT_DUE'
        super().save(*args, **kwargs)

    def recalculate_payment_status(self):
        """Đối soát số đã thu và trạng thái từ các phân bổ đã xác nhận."""
        confirmed_amount = (
            self.allocations.filter(payment__status='CONFIRMED').aggregate(
                total=Sum('amount')
            )['total']
            or 0
        )
        self.amount_paid = min(confirmed_amount, self.amount_due)
        self.balance = max(self.amount_due - self.amount_paid, 0)

        if self.status not in {'WAIVED', 'CANCELLED', 'REFUNDED'}:
            if self.balance == 0:
                self.status = 'PAID'
            elif self.amount_paid > 0:
                self.status = 'PARTIAL'
            elif self.due_date < timezone.localdate():
                self.status = 'OVERDUE'
            elif self.due_date == timezone.localdate():
                self.status = 'DUE'
            else:
                self.status = 'NOT_DUE'

        self.save(update_fields=['amount_paid', 'balance', 'status', 'updated_at'])


class InvoiceAdjustment(models.Model):
    ADJUSTMENT_TYPE_CHOICES = [
        ('DISCOUNT', 'Giảm giá'),
        ('PRORATE', 'Pro-rata tháng đầu'),
        ('PENALTY', 'Phạt'),
        ('CORRECTION', 'Điều chỉnh'),
        ('OTHER', 'Khác'),
    ]

    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name='adjustments', verbose_name='Hóa đơn')
    adjustment_type = models.CharField(max_length=20, choices=ADJUSTMENT_TYPE_CHOICES, verbose_name='Loại điều chỉnh')
    amount = models.DecimalField(max_digits=12, decimal_places=0, verbose_name='Số tiền')
    reason = models.TextField(verbose_name='Lý do')
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, verbose_name='Người phê duyệt')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Ngày tạo')

    class Meta:
        verbose_name = 'Điều chỉnh hóa đơn'
        verbose_name_plural = 'Điều chỉnh hóa đơn'

    def __str__(self):
        return f"{self.get_adjustment_type_display()} - {self.invoice.code}"


class Payment(models.Model):
    METHOD_CHOICES = [
        ('CASH', 'Tiền mặt'),
        ('BANK_TRANSFER', 'Chuyển khoản'),
        ('MOMO', 'MoMo'),
        ('ZALOPAY', 'ZaloPay'),
        ('OTHER', 'Khác'),
    ]

    STATUS_CHOICES = [
        ('PENDING', 'Chờ xác nhận'),
        ('CONFIRMED', 'Đã xác nhận'),
        ('REJECTED', 'Từ chối'),
        ('CANCELLED', 'Đã hủy'),
    ]

    code = models.CharField(max_length=30, unique=True, blank=True, editable=False, verbose_name='Mã thanh toán', help_text='Tự động tạo khi lưu.')
    student = models.ForeignKey('academics.Student', on_delete=models.CASCADE, related_name='payments', verbose_name='Học viên')
    amount = models.DecimalField(max_digits=12, decimal_places=0, verbose_name='Số tiền (VNĐ)')
    paid_at = models.DateTimeField(default=timezone.now, verbose_name='Ngày thanh toán')
    method = models.CharField(max_length=20, choices=METHOD_CHOICES, verbose_name='Hình thức')
    bank_ref = models.CharField(max_length=100, blank=True, verbose_name='Mã giao dịch ngân hàng')
    proof_document = models.FileField(upload_to='payment_proofs/', blank=True, null=True, verbose_name='Chứng từ')
    confirmed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='confirmed_payments', verbose_name='Người xác nhận')
    confirmed_at = models.DateTimeField(null=True, blank=True, verbose_name='Ngày xác nhận')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING', verbose_name='Trạng thái')
    note = models.TextField(blank=True, verbose_name='Ghi chú')
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='created_payments', verbose_name='Người tạo')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Ngày tạo')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Ngày cập nhật')

    history = HistoricalRecords()

    class Meta:
        verbose_name = 'Thanh toán'
        verbose_name_plural = 'Thanh toán'
        ordering = ['-paid_at']

    def __str__(self):
        return f"{self.code}"

    def save(self, *args, **kwargs):
        previous_status = None
        if self.pk:
            previous_status = Payment.objects.filter(pk=self.pk).values_list(
                'status', flat=True
            ).first()
        if not self.code:
            self.code = generate_code(Payment, 'TT', date_scoped=True)
        super().save(*args, **kwargs)
        if previous_status is not None and previous_status != self.status:
            for invoice in Invoice.objects.filter(allocations__payment=self).distinct():
                invoice.recalculate_payment_status()


class PaymentAllocation(models.Model):
    payment = models.ForeignKey(Payment, on_delete=models.CASCADE, related_name='allocations', verbose_name='Thanh toán')
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name='allocations', verbose_name='Hóa đơn')
    amount = models.DecimalField(max_digits=12, decimal_places=0, verbose_name='Số tiền phân bổ (VNĐ)')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Ngày tạo')

    class Meta:
        verbose_name = 'Phân bổ thanh toán'
        verbose_name_plural = 'Phân bổ thanh toán'
        unique_together = ['payment', 'invoice']

    def __str__(self):
        return f"{self.payment.code} -> {self.invoice.code}"

    def clean(self):
        super().clean()
        if self.payment_id and self.invoice_id and self.amount is not None:
            if self.payment.student_id != self.invoice.student_id:
                raise ValidationError(
                    'Thanh toán và hóa đơn phải thuộc cùng một học viên.'
                )
            allocated = (
                PaymentAllocation.objects.filter(payment=self.payment)
                .exclude(pk=self.pk)
                .aggregate(total=Sum('amount'))['total']
                or 0
            )
            if allocated + self.amount > self.payment.amount:
                raise ValidationError(
                    'Tổng số tiền phân bổ không được vượt số tiền thanh toán.'
                )
        if self.amount is not None and self.amount <= 0:
            raise ValidationError('Số tiền phân bổ phải lớn hơn 0.')

    def save(self, *args, **kwargs):
        self.full_clean()
        previous_invoice_id = None
        if self.pk:
            previous_invoice_id = PaymentAllocation.objects.filter(
                pk=self.pk
            ).values_list('invoice_id', flat=True).first()
        super().save(*args, **kwargs)
        self.invoice.recalculate_payment_status()
        if previous_invoice_id and previous_invoice_id != self.invoice_id:
            Invoice.objects.get(pk=previous_invoice_id).recalculate_payment_status()

    def delete(self, *args, **kwargs):
        invoice = self.invoice
        result = super().delete(*args, **kwargs)
        invoice.recalculate_payment_status()
        return result


class Discount(models.Model):
    DISCOUNT_TYPE_CHOICES = [
        ('SCHOLARSHIP', 'Học bổng'),
        ('PROMOTION', 'Khuyến mãi'),
        ('SIBLING', 'Anh chị em'),
        ('EARLY_BIRD', 'Đóng sớm'),
        ('OTHER', 'Khác'),
    ]

    STATUS_CHOICES = [
        ('PENDING', 'Chờ duyệt'),
        ('APPROVED', 'Đã duyệt'),
        ('REJECTED', 'Từ chối'),
    ]

    student = models.ForeignKey('academics.Student', on_delete=models.CASCADE, verbose_name='Học viên')
    invoice = models.ForeignKey(Invoice, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='Hóa đơn')
    discount_type = models.CharField(max_length=20, choices=DISCOUNT_TYPE_CHOICES, verbose_name='Loại giảm giá')
    amount = models.DecimalField(max_digits=12, decimal_places=0, verbose_name='Số tiền giảm')
    reason = models.TextField(verbose_name='Lý do')
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='Người phê duyệt')
    approved_at = models.DateTimeField(null=True, blank=True, verbose_name='Ngày phê duyệt')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING', verbose_name='Trạng thái')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Ngày tạo')

    class Meta:
        verbose_name = 'Giảm giá'
        verbose_name_plural = 'Giảm giá'

    def __str__(self):
        return f"{self.get_discount_type_display()} - {self.student}"


class Refund(models.Model):
    STATUS_CHOICES = [
        ('PENDING', 'Chờ duyệt'),
        ('APPROVED', 'Đã duyệt'),
        ('PROCESSED', 'Đã xử lý'),
        ('REJECTED', 'Từ chối'),
    ]

    code = models.CharField(max_length=30, unique=True, blank=True, editable=False, verbose_name='Mã hoàn tiền', help_text='Tự động tạo khi lưu.')
    student = models.ForeignKey('academics.Student', on_delete=models.CASCADE, verbose_name='Học viên')
    invoice = models.ForeignKey(Invoice, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='Hóa đơn')
    original_payment = models.ForeignKey(Payment, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='Thanh toán gốc')
    amount = models.DecimalField(max_digits=12, decimal_places=0, verbose_name='Số tiền hoàn')
    reason = models.TextField(verbose_name='Lý do hoàn tiền')
    sessions_used = models.IntegerField(default=0, verbose_name='Số buổi đã học')
    sessions_total = models.IntegerField(default=0, verbose_name='Tổng số buổi')
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_refunds', verbose_name='Người phê duyệt')
    approved_at = models.DateTimeField(null=True, blank=True, verbose_name='Ngày phê duyệt')
    processed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='processed_refunds', verbose_name='Người xử lý')
    processed_at = models.DateTimeField(null=True, blank=True, verbose_name='Ngày xử lý')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING', verbose_name='Trạng thái')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Ngày tạo')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Ngày cập nhật')

    history = HistoricalRecords()

    class Meta:
        verbose_name = 'Hoàn tiền'
        verbose_name_plural = 'Hoàn tiền'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.code} - {self.student}"

    def save(self, *args, **kwargs):
        if not self.code:
            self.code = generate_code(Refund, 'HT', date_scoped=True)
        super().save(*args, **kwargs)
