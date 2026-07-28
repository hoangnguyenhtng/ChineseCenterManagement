from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils import timezone
from simple_history.models import HistoricalRecords
from apps.code_generator import generate_code

class Teacher(models.Model):
    STATUS_CHOICES = [
        ('ACTIVE', 'Đang hoạt động'),
        ('INACTIVE', 'Tạm nghỉ'),
        ('TERMINATED', 'Đã nghỉ'),
    ]

    code = models.CharField(max_length=20, unique=True, blank=True, editable=False, verbose_name='Mã giáo viên', help_text='Tự động tạo khi lưu.')
    full_name = models.CharField(max_length=150, verbose_name='Họ và tên')
    phone = models.CharField(max_length=20, verbose_name='Số điện thoại')
    email = models.EmailField(blank=True, verbose_name='Email')
    date_of_birth = models.DateField(null=True, blank=True, verbose_name='Ngày sinh')
    nationality = models.CharField(max_length=50, default='Việt Nam', verbose_name='Quốc tịch')
    qualification = models.TextField(blank=True, verbose_name='Bằng cấp/Chứng chỉ')
    teaching_levels = models.CharField(max_length=100, blank=True, verbose_name='Trình độ có thể dạy', help_text='VD: HSK1,HSK2,HSK3')
    bio = models.TextField(blank=True, verbose_name='Giới thiệu')
    hourly_rate = models.DecimalField(max_digits=12, decimal_places=0, default=0, verbose_name='Thù lao/buổi (VNĐ)')
    account = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='Tài khoản')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='ACTIVE', verbose_name='Trạng thái')
    join_date = models.DateField(auto_now_add=True, verbose_name='Ngày tham gia')
    note = models.TextField(blank=True, verbose_name='Ghi chú')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Ngày tạo')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Ngày cập nhật')
    
    history = HistoricalRecords()

    class Meta:
        verbose_name = 'Giáo viên'
        verbose_name_plural = 'Giáo viên'
        ordering = ['full_name']

    def __str__(self):
        return f"{self.code} - {self.full_name}"

    def save(self, *args, **kwargs):
        if not self.code:
            self.code = generate_code(Teacher, 'GV')
        super().save(*args, **kwargs)

class TeacherAvailability(models.Model):
    DAY_CHOICES = [
        (0, 'Thứ 2'),
        (1, 'Thứ 3'),
        (2, 'Thứ 4'),
        (3, 'Thứ 5'),
        (4, 'Thứ 6'),
        (5, 'Thứ 7'),
        (6, 'Chủ nhật'),
    ]

    teacher = models.ForeignKey(Teacher, on_delete=models.CASCADE, related_name='availabilities', verbose_name='Giáo viên')
    day_of_week = models.IntegerField(choices=DAY_CHOICES, verbose_name='Ngày trong tuần')
    start_time = models.TimeField(verbose_name='Giờ bắt đầu')
    end_time = models.TimeField(verbose_name='Giờ kết thúc')
    is_available = models.BooleanField(default=True, verbose_name='Khả dụng')

    class Meta:
        verbose_name = 'Khung giờ khả dụng'
        verbose_name_plural = 'Khung giờ khả dụng'
        ordering = ['day_of_week', 'start_time']

    def __str__(self):
        return f"{self.teacher} - {self.get_day_of_week_display()} ({self.start_time} - {self.end_time})"

    def clean(self):
        super().clean()
        if self.start_time and self.end_time and self.start_time >= self.end_time:
            raise ValidationError('Giờ kết thúc phải sau giờ bắt đầu.')
        if not all((self.teacher_id, self.day_of_week is not None, self.start_time, self.end_time)):
            return
        overlaps = TeacherAvailability.objects.filter(
            teacher=self.teacher,
            day_of_week=self.day_of_week,
            is_available=True,
            start_time__lt=self.end_time,
            end_time__gt=self.start_time,
        ).exclude(pk=self.pk)
        if self.is_available and overlaps.exists():
            raise ValidationError('Khung giờ này bị trùng với một khung giờ khả dụng khác.')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

class TeacherAssignment(models.Model):
    ROLE_CHOICES = [
        ('MAIN', 'Giáo viên chính'),
        ('SUBSTITUTE', 'Giáo viên thay'),
        ('ASSISTANT', 'Trợ giảng'),
    ]
    STATUS_CHOICES = [
        ('DRAFT', 'Nháp'),
        ('OFFERED', 'Đã đề xuất'),
        ('ACCEPTED', 'Đã chấp nhận'),
        ('REJECTED', 'Từ chối'),
        ('CONFIRMED', 'Đã xác nhận'),
        ('CANCELLED', 'Đã hủy'),
        ('ENDED', 'Kết thúc'),
    ]

    teacher = models.ForeignKey(Teacher, on_delete=models.CASCADE, related_name='assignments', verbose_name='Giáo viên')
    class_obj = models.ForeignKey('academics.Class', on_delete=models.CASCADE, related_name='teacher_assignments', verbose_name='Lớp học')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='MAIN', verbose_name='Vai trò')
    start_date = models.DateField(verbose_name='Từ ngày')
    end_date = models.DateField(null=True, blank=True, verbose_name='Đến ngày')
    rate_snapshot = models.DecimalField(max_digits=12, decimal_places=0, default=0, verbose_name='Thù lao/buổi tại thời điểm')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='DRAFT', verbose_name='Trạng thái')
    responded_at = models.DateTimeField(null=True, blank=True, verbose_name='Thời gian phản hồi')
    rejection_reason = models.TextField(blank=True, verbose_name='Lý do từ chối')
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_teacher_assignments', verbose_name='Người phê duyệt')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Ngày tạo')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Ngày cập nhật')
    
    history = HistoricalRecords()

    class Meta:
        verbose_name = 'Phân công giáo viên'
        verbose_name_plural = 'Phân công giáo viên'
        ordering = ['-start_date']

    def __str__(self):
        return f"{self.teacher} - {self.class_obj} ({self.get_role_display()})"

    def clean(self):
        super().clean()
        if self.end_date and self.start_date and self.end_date < self.start_date:
            raise ValidationError('Ngày kết thúc không được trước ngày bắt đầu.')

    def save(self, *args, **kwargs):
        if not self.rate_snapshot and self.teacher_id:
            self.rate_snapshot = self.teacher.hourly_rate
        if self.status in {'ACCEPTED', 'REJECTED'} and not self.responded_at:
            self.responded_at = timezone.now()
        self.full_clean()
        super().save(*args, **kwargs)
        if (
            self.role == 'MAIN'
            and self.status == 'CONFIRMED'
            and self.class_obj.main_teacher_id != self.teacher_id
        ):
            self.class_obj.main_teacher = self.teacher
            self.class_obj.save(update_fields=['main_teacher', 'updated_at'])


class TeacherTimesheet(models.Model):
    STATUS_CHOICES = [
        ('DRAFT', 'Nháp'),
        ('SUBMITTED', 'Đã gửi'),
        ('CONFIRMED', 'Đã xác nhận'),
        ('PAID', 'Đã thanh toán'),
    ]

    teacher = models.ForeignKey(Teacher, on_delete=models.CASCADE, related_name='timesheets', verbose_name='Giáo viên')
    period = models.CharField(max_length=7, verbose_name='Kỳ', help_text='YYYY-MM')
    total_planned_sessions = models.IntegerField(default=0, verbose_name='Tổng buổi dự kiến')
    total_actual_sessions = models.IntegerField(default=0, verbose_name='Tổng buổi thực tế')
    total_substitute_sessions = models.IntegerField(default=0, verbose_name='Buổi dạy thay')
    total_absent_sessions = models.IntegerField(default=0, verbose_name='Buổi vắng')
    total_amount = models.DecimalField(max_digits=12, decimal_places=0, default=0, verbose_name='Tổng thù lao (VNĐ)')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='DRAFT', verbose_name='Trạng thái')
    confirmed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='confirmed_teacher_timesheets', verbose_name='Người xác nhận')
    note = models.TextField(blank=True, verbose_name='Ghi chú')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Ngày tạo')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Ngày cập nhật')

    class Meta:
        verbose_name = 'Bảng chấm công'
        verbose_name_plural = 'Bảng chấm công'
        unique_together = ['teacher', 'period']
        ordering = ['-period']

    def __str__(self):
        return f"Bảng chấm công {self.teacher} - {self.period}"
