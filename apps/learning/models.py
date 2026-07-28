from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from simple_history.models import HistoricalRecords

class Attendance(models.Model):
    STATUS_CHOICES = [
        ('PRESENT', 'Có mặt'),
        ('LATE', 'Đi trễ'),
        ('EXCUSED_ABSENCE', 'Vắng có phép'),
        ('UNEXCUSED_ABSENCE', 'Vắng không phép'),
        ('TECHNICAL_ISSUE', 'Lỗi kỹ thuật'),
        ('MAKEUP_REQUIRED', 'Cần học bù'),
        ('MAKEUP_COMPLETED', 'Đã học bù'),
    ]

    session = models.ForeignKey('academics.ClassSession', on_delete=models.CASCADE, related_name='attendances', verbose_name='Buổi học')
    student = models.ForeignKey('academics.Student', on_delete=models.CASCADE, related_name='attendances', verbose_name='Học viên')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PRESENT', verbose_name='Trạng thái')
    late_minutes = models.IntegerField(default=0, verbose_name='Số phút trễ')
    joined_at = models.TimeField(null=True, blank=True, verbose_name='Giờ tham gia')
    left_at = models.TimeField(null=True, blank=True, verbose_name='Giờ rời')
    reason = models.TextField(blank=True, verbose_name='Lý do')
    teacher_note = models.TextField(blank=True, verbose_name='Ghi chú GV')
    updated_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, verbose_name='Người cập nhật')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    history = HistoricalRecords()

    class Meta:
        verbose_name = 'Điểm danh'
        verbose_name_plural = 'Điểm danh'
        unique_together = ['session', 'student']
        ordering = ['session', 'student']

    def __str__(self):
        return f"{self.student} - {self.session} - {self.get_status_display()}"

    def clean(self):
        super().clean()
        if self.session_id and self.student_id:
            is_enrolled = self.student.enrollments.filter(
                class_obj=self.session.class_obj,
                status__in={'ACTIVE', 'TRIAL'},
            ).exists()
            if not is_enrolled:
                raise ValidationError(
                    'Chỉ có thể điểm danh học viên đang học hoặc học thử trong lớp này.'
                )
        if self.status != 'LATE' and self.late_minutes:
            raise ValidationError(
                'Chỉ nhập số phút trễ khi trạng thái là Đi trễ.'
            )

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class LearningProgress(models.Model):
    PERIOD_CHOICES = [
        ('MONTHLY', 'Hàng tháng'),
        ('MID_COURSE', 'Giữa khóa'),
        ('END_COURSE', 'Cuối khóa'),
    ]

    student = models.ForeignKey('academics.Student', on_delete=models.CASCADE, verbose_name='Học viên')
    enrollment = models.ForeignKey('academics.ClassEnrollment', null=True, on_delete=models.SET_NULL, verbose_name='Đăng ký lớp')
    period_type = models.CharField(max_length=20, choices=PERIOD_CHOICES, verbose_name='Loại kỳ đánh giá')
    period_label = models.CharField(max_length=50, verbose_name='Kỳ đánh giá', help_text='VD: 2026-07, Giữa khóa HSK1')
    
    listening = models.IntegerField(null=True, blank=True, verbose_name='Nghe')
    speaking = models.IntegerField(null=True, blank=True, verbose_name='Nói')
    reading = models.IntegerField(null=True, blank=True, verbose_name='Đọc')
    writing = models.IntegerField(null=True, blank=True, verbose_name='Viết')
    overall_score = models.IntegerField(null=True, blank=True, verbose_name='Điểm tổng')
    
    attendance_rate = models.DecimalField(max_digits=5, decimal_places=2, null=True, verbose_name='Tỷ lệ chuyên cần (%)')
    teacher_comment = models.TextField(blank=True, verbose_name='Nhận xét giáo viên')
    recommendation = models.TextField(blank=True, verbose_name='Đề xuất')
    
    evaluated_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, verbose_name='Người đánh giá')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    history = HistoricalRecords()

    class Meta:
        verbose_name = 'Tiến độ học tập'
        verbose_name_plural = 'Tiến độ học tập'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.student} - {self.period_label}"
