from django.db import models
from django.contrib.auth import get_user_model
from simple_history.models import HistoricalRecords
from apps.code_generator import generate_code

User = get_user_model()


class Lead(models.Model):
    SOURCE_CHOICES = [
        ('FACEBOOK', 'Facebook'),
        ('ZALO', 'Zalo'),
        ('WEBSITE', 'Website'),
        ('REFERRAL', 'Giới thiệu'),
        ('WALK_IN', 'Đến trực tiếp'),
        ('OTHER', 'Khác')
    ]
    
    STATUS_CHOICES = [
        ('NEW', 'Mới'),
        ('CONTACTED', 'Đã liên hệ'),
        ('CONSULTING', 'Đang tư vấn'),
        ('TEST_SCHEDULED', 'Đã hẹn test'),
        ('TESTED', 'Đã test'),
        ('TRIAL_BOOKED', 'Đã đặt học thử'),
        ('TRIAL_COMPLETED', 'Đã học thử'),
        ('FOLLOW_UP', 'Đang theo dõi'),
        ('CONVERTED', 'Đã chuyển đổi'),
        ('LOST', 'Đã mất'),
        ('UNRESPONSIVE', 'Không phản hồi')
    ]

    id = models.BigAutoField(primary_key=True)
    code = models.CharField(
        max_length=20,
        unique=True,
        blank=True,
        editable=False,
        verbose_name='Mã lead',
        help_text='Tự động tạo khi lưu.',
    )
    full_name = models.CharField(max_length=150, verbose_name='Họ và tên')
    phone = models.CharField(max_length=20, verbose_name='Số điện thoại')
    email = models.EmailField(blank=True, verbose_name='Email')
    birth_year = models.IntegerField(null=True, blank=True, verbose_name='Năm sinh')
    current_level = models.CharField(max_length=20, blank=True, verbose_name='Trình độ hiện tại', help_text='VD: Chưa học, HSK1, HSK2...')
    target_level = models.CharField(max_length=20, blank=True, verbose_name='Trình độ mục tiêu')
    goal = models.TextField(blank=True, verbose_name='Mục tiêu học')
    available_time = models.TextField(blank=True, verbose_name='Khung giờ có thể học')
    source = models.CharField(max_length=50, choices=SOURCE_CHOICES, verbose_name='Nguồn')
    owner = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='Người phụ trách', related_name='owned_leads')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='NEW', verbose_name='Trạng thái')
    next_followup = models.DateField(null=True, blank=True, verbose_name='Ngày liên hệ tiếp')
    lost_reason = models.TextField(blank=True, verbose_name='Lý do mất')
    note = models.TextField(blank=True, verbose_name='Ghi chú')
    converted_student = models.ForeignKey('academics.Student', on_delete=models.SET_NULL, null=True, blank=True, related_name='converted_from_leads', verbose_name='Học viên đã chuyển đổi')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Ngày tạo')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Ngày cập nhật')

    history = HistoricalRecords()

    class Meta:
        verbose_name = 'Lead tuyển sinh'
        verbose_name_plural = 'Lead tuyển sinh'
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(fields=['phone'], name='unique_lead_phone')
        ]

    def __str__(self):
        return f"{self.code} - {self.full_name}"

    def save(self, *args, **kwargs):
        if not self.code:
            self.code = generate_code(Lead, 'LD', date_scoped=True)
        super().save(*args, **kwargs)


class ContactHistory(models.Model):
    CONTACT_TYPE_CHOICES = [
        ('CALL', 'Gọi điện'),
        ('MESSAGE', 'Nhắn tin'),
        ('EMAIL', 'Email'),
        ('MEETING', 'Gặp mặt'),
        ('OTHER', 'Khác')
    ]

    id = models.BigAutoField(primary_key=True)
    lead = models.ForeignKey(Lead, on_delete=models.CASCADE, related_name='contacts', verbose_name='Lead')
    contacted_by = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='Người liên hệ')
    contact_type = models.CharField(max_length=20, choices=CONTACT_TYPE_CHOICES, verbose_name='Loại liên hệ')
    content = models.TextField(verbose_name='Nội dung')
    result = models.TextField(blank=True, verbose_name='Kết quả')
    next_action = models.TextField(blank=True, verbose_name='Hành động tiếp theo')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Ngày tạo')

    class Meta:
        verbose_name = 'Lịch sử liên hệ'
        verbose_name_plural = 'Lịch sử liên hệ'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.lead.full_name} - {self.get_contact_type_display()} - {self.created_at.strftime('%d/%m/%Y')}"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self.lead.status == 'NEW':
            self.lead.status = 'CONTACTED'
            self.lead.save(update_fields=['status', 'updated_at'])


class PlacementTest(models.Model):
    id = models.BigAutoField(primary_key=True)
    lead = models.ForeignKey(Lead, on_delete=models.CASCADE, related_name='tests', verbose_name='Lead')
    test_date = models.DateTimeField(verbose_name='Ngày test')
    tester = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, verbose_name='Người test')
    listening_score = models.DecimalField(max_digits=5, decimal_places=1, null=True, blank=True, verbose_name='Điểm Nghe')
    reading_score = models.DecimalField(max_digits=5, decimal_places=1, null=True, blank=True, verbose_name='Điểm Đọc')
    speaking_score = models.DecimalField(max_digits=5, decimal_places=1, null=True, blank=True, verbose_name='Điểm Nói')
    writing_score = models.DecimalField(max_digits=5, decimal_places=1, null=True, blank=True, verbose_name='Điểm Viết')
    total_score = models.DecimalField(max_digits=5, decimal_places=1, null=True, blank=True, verbose_name='Tổng điểm')
    recommended_level = models.CharField(max_length=20, blank=True, verbose_name='Trình độ đề xuất')
    note = models.TextField(blank=True, verbose_name='Ghi chú')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Ngày tạo')

    class Meta:
        verbose_name = 'Bài test đầu vào'
        verbose_name_plural = 'Bài test đầu vào'
        ordering = ['-test_date']

    def __str__(self):
        return f"Test {self.lead.full_name} - {self.test_date.strftime('%d/%m/%Y')}"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self.lead.status in {
            'NEW', 'CONTACTED', 'CONSULTING', 'TEST_SCHEDULED'
        }:
            self.lead.status = 'TESTED'
            self.lead.save(update_fields=['status', 'updated_at'])


class TrialRegistration(models.Model):
    STATUS_CHOICES = [
        ('REGISTERED', 'Đã đăng ký'),
        ('CONFIRMED', 'Đã xác nhận'),
        ('ATTENDED', 'Đã tham gia'),
        ('NO_SHOW', 'Vắng mặt'),
        ('CANCELLED', 'Đã hủy')
    ]

    FIT_LEVEL_CHOICES = [
        ('GOOD', 'Phù hợp'),
        ('FAIR', 'Tạm được'),
        ('POOR', 'Chưa phù hợp')
    ]

    id = models.BigAutoField(primary_key=True)
    lead = models.ForeignKey(Lead, on_delete=models.CASCADE, related_name='trials', verbose_name='Lead')
    trial_class = models.ForeignKey('academics.Class', on_delete=models.SET_NULL, null=True, verbose_name='Lớp học thử')
    trial_date = models.DateTimeField(verbose_name='Ngày học thử')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='REGISTERED', verbose_name='Trạng thái')
    teacher_feedback = models.TextField(blank=True, verbose_name='Nhận xét của giáo viên')
    student_feedback = models.TextField(blank=True, verbose_name='Phản hồi học viên')
    fit_level = models.CharField(max_length=10, choices=FIT_LEVEL_CHOICES, blank=True, verbose_name='Mức độ phù hợp')
    recommended_class = models.ForeignKey('academics.Class', on_delete=models.SET_NULL, null=True, blank=True, related_name='trial_recommendations', verbose_name='Lớp đề xuất')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Ngày tạo')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Ngày cập nhật')

    class Meta:
        verbose_name = 'Đăng ký học thử'
        verbose_name_plural = 'Đăng ký học thử'
        ordering = ['-trial_date']

    def __str__(self):
        return f"Học thử {self.lead.full_name} - Lớp {self.trial_class}"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        terminal_statuses = {'CONVERTED', 'LOST', 'UNRESPONSIVE'}
        if self.lead.status in terminal_statuses:
            return
        target_status = (
            'TRIAL_COMPLETED' if self.status == 'ATTENDED' else 'TRIAL_BOOKED'
        )
        progress_order = {
            'NEW': 0,
            'CONTACTED': 1,
            'CONSULTING': 2,
            'TEST_SCHEDULED': 3,
            'TESTED': 4,
            'TRIAL_BOOKED': 5,
            'FOLLOW_UP': 5,
            'TRIAL_COMPLETED': 6,
        }
        if progress_order.get(self.lead.status, 0) < progress_order[target_status]:
            self.lead.status = target_status
            self.lead.save(update_fields=['status', 'updated_at'])
