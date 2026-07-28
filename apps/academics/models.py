from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from simple_history.models import HistoricalRecords
from apps.code_generator import generate_code

class HSKLevel(models.Model):
    level = models.IntegerField(unique=True, verbose_name='Cấp độ', help_text='1-6')
    name = models.CharField(max_length=50, verbose_name='Tên', help_text='VD: HSK1, HSK2')
    description = models.TextField(blank=True, verbose_name='Mô tả')
    order = models.IntegerField(default=0)

    class Meta:
        verbose_name = 'Cấp độ HSK'
        verbose_name_plural = 'Cấp độ HSK'
        ordering = ['level']

    def __str__(self):
        return self.name

class Student(models.Model):
    STATUS_CHOICES = [
        ('WAITING_CLASS', 'Chờ xếp lớp'),
        ('ACTIVE', 'Đang học'),
        ('PAUSED', 'Tạm nghỉ'),
        ('COMPLETED', 'Đã hoàn thành'),
        ('DROPPED', 'Đã nghỉ'),
    ]

    code = models.CharField(max_length=20, unique=True, blank=True, editable=False, verbose_name='Mã học viên', help_text='Tự động tạo khi lưu.')
    full_name = models.CharField(max_length=150, verbose_name='Họ và tên')
    phone = models.CharField(max_length=20, verbose_name='Số điện thoại')
    email = models.EmailField(blank=True)
    date_of_birth = models.DateField(null=True, blank=True, verbose_name='Ngày sinh')
    guardian_name = models.CharField(max_length=150, blank=True, verbose_name='Tên phụ huynh')
    guardian_phone = models.CharField(max_length=20, blank=True, verbose_name='SĐT phụ huynh')
    guardian_relation = models.CharField(max_length=50, blank=True, verbose_name='Quan hệ')
    join_date = models.DateField(auto_now_add=True, verbose_name='Ngày tham gia')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='WAITING_CLASS', verbose_name='Trạng thái')
    account = models.OneToOneField(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, verbose_name='Tài khoản')
    note = models.TextField(blank=True, verbose_name='Ghi chú')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    history = HistoricalRecords()

    class Meta:
        verbose_name = 'Học viên'
        verbose_name_plural = 'Học viên'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.code} - {self.full_name}"

    def save(self, *args, **kwargs):
        if not self.code:
            self.code = generate_code(Student, 'HV', date_scoped=True)
        super().save(*args, **kwargs)

class Course(models.Model):
    STATUS_CHOICES = [
        ('ACTIVE', 'Đang mở'),
        ('INACTIVE', 'Ngừng'),
    ]

    code = models.CharField(max_length=20, unique=True, blank=True, editable=False, verbose_name='Mã khóa học', help_text='Tự động tạo khi lưu.')
    name = models.CharField(max_length=200, verbose_name='Tên khóa học')
    hsk_level = models.ForeignKey(HSKLevel, on_delete=models.PROTECT, verbose_name='Cấp độ HSK')
    total_sessions = models.IntegerField(verbose_name='Tổng số buổi')
    sessions_per_week = models.IntegerField(default=2, verbose_name='Số buổi/tuần')
    duration_minutes = models.IntegerField(default=90, verbose_name='Thời lượng (phút)')
    tuition_total = models.DecimalField(max_digits=12, decimal_places=0, verbose_name='Học phí toàn khóa (VNĐ)')
    monthly_fee = models.DecimalField(max_digits=12, decimal_places=0, verbose_name='Học phí/tháng (VNĐ)')
    description = models.TextField(blank=True, verbose_name='Mô tả')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='ACTIVE', verbose_name='Trạng thái')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    history = HistoricalRecords()

    class Meta:
        verbose_name = 'Khóa học'
        verbose_name_plural = 'Khóa học'
        ordering = ['hsk_level', 'name']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.code:
            self.code = generate_code(Course, 'KH')
        super().save(*args, **kwargs)

class Class(models.Model):
    PLATFORM_CHOICES = [
        ('ZOOM', 'Zoom'),
        ('GOOGLE_MEET', 'Google Meet'),
        ('OTHER', 'Khác'),
    ]
    STATUS_CHOICES = [
        ('DRAFT', 'Nháp'),
        ('RECRUITING', 'Đang tuyển'),
        ('WAITING', 'Chờ khai giảng'),
        ('OPEN', 'Đã mở'),
        ('FULL', 'Đã đủ'),
        ('IN_PROGRESS', 'Đang học'),
        ('PAUSED', 'Tạm dừng'),
        ('COMPLETED', 'Hoàn thành'),
        ('CANCELLED', 'Đã hủy'),
    ]

    code = models.CharField(max_length=20, unique=True, blank=True, editable=False, verbose_name='Mã lớp', help_text='Tự động tạo khi lưu.')
    name = models.CharField(max_length=200, verbose_name='Tên lớp')
    course = models.ForeignKey(Course, on_delete=models.PROTECT, verbose_name='Khóa học')
    main_teacher = models.ForeignKey('teachers.Teacher', null=True, blank=True, on_delete=models.SET_NULL, verbose_name='Giáo viên chính')
    start_date = models.DateField(null=True, blank=True, verbose_name='Ngày bắt đầu')
    end_date = models.DateField(null=True, blank=True, verbose_name='Ngày kết thúc')
    schedule_text = models.CharField(max_length=200, blank=True, verbose_name='Lịch học', help_text='VD: T2,T5 19:30-21:00')
    max_students = models.IntegerField(default=7, verbose_name='Sĩ số tối đa')
    target_students = models.IntegerField(default=6, verbose_name='Sĩ số mục tiêu')
    meeting_link = models.URLField(blank=True, verbose_name='Link học online')
    meeting_platform = models.CharField(max_length=50, blank=True, choices=PLATFORM_CHOICES, verbose_name='Nền tảng họp')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='DRAFT', verbose_name='Trạng thái')
    note = models.TextField(blank=True, verbose_name='Ghi chú')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    history = HistoricalRecords()

    class Meta:
        verbose_name = 'Lớp học'
        verbose_name_plural = 'Lớp học'
        ordering = ['-start_date']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.code:
            self.code = generate_code(Class, 'LOP', date_scoped=True)
        super().save(*args, **kwargs)

    @property
    def current_students_count(self):
        return self.enrollments.filter(status='ACTIVE').count()

    @property
    def is_full(self):
        return self.current_students_count >= self.max_students

class ClassEnrollment(models.Model):
    STATUS_CHOICES = [
        ('TRIAL', 'Học thử'),
        ('WAITING_CLASS', 'Chờ lớp'),
        ('ACTIVE', 'Đang học'),
        ('PAUSED', 'Bảo lưu'),
        ('TRANSFER_PENDING', 'Chờ chuyển lớp'),
        ('COMPLETED', 'Hoàn thành'),
        ('DROPPED', 'Nghỉ học'),
        ('CANCELLED', 'Đã hủy'),
    ]

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='enrollments', verbose_name='Học viên')
    class_obj = models.ForeignKey(Class, on_delete=models.CASCADE, related_name='enrollments', db_column='class_id', verbose_name='Lớp học')
    enroll_date = models.DateField(auto_now_add=True, verbose_name='Ngày đăng ký')
    start_date = models.DateField(null=True, blank=True, verbose_name='Ngày bắt đầu')
    end_date = models.DateField(null=True, blank=True, verbose_name='Ngày kết thúc')
    entry_session = models.IntegerField(default=1, verbose_name='Buổi bắt đầu')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='ACTIVE', verbose_name='Trạng thái')
    exit_reason = models.TextField(blank=True, verbose_name='Lý do rời lớp')
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, verbose_name='Người duyệt')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    history = HistoricalRecords()

    class Meta:
        verbose_name = 'Đăng ký lớp'
        verbose_name_plural = 'Đăng ký lớp'
        unique_together = ['student', 'class_obj']
        ordering = ['-enroll_date']

    def __str__(self):
        return f"{self.student} - {self.class_obj}"

    def clean(self):
        super().clean()
        if not self.class_obj_id:
            return
        if self.status == 'ACTIVE':
            if self.class_obj.status in {'DRAFT', 'CANCELLED', 'COMPLETED'}:
                raise ValidationError(
                    'Không thể xếp học viên đang học vào lớp nháp, đã hủy hoặc đã hoàn thành.'
                )
            active_count = self.class_obj.enrollments.filter(
                status='ACTIVE'
            ).exclude(pk=self.pk).count()
            if active_count >= self.class_obj.max_students:
                raise ValidationError(
                    f'Lớp đã đủ sĩ số tối đa ({self.class_obj.max_students} học viên).'
                )

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
        if self.status == 'ACTIVE' and self.student.status != 'ACTIVE':
            self.student.status = 'ACTIVE'
            self.student.save(update_fields=['status', 'updated_at'])

class ClassSession(models.Model):
    STATUS_CHOICES = [
        ('SCHEDULED', 'Đã lên lịch'),
        ('COMPLETED', 'Đã hoàn thành'),
        ('RESCHEDULED', 'Đổi lịch'),
        ('CANCELLED', 'Đã hủy'),
        ('TEACHER_ABSENT', 'GV vắng'),
        ('CENTER_CANCELLED', 'TT hủy'),
        ('HOLIDAY', 'Nghỉ lễ'),
    ]

    class_obj = models.ForeignKey(Class, on_delete=models.CASCADE, related_name='sessions', verbose_name='Lớp học')
    session_number = models.IntegerField(verbose_name='Buổi số')
    study_date = models.DateField(verbose_name='Ngày học')
    start_time = models.TimeField(verbose_name='Giờ bắt đầu')
    end_time = models.TimeField(verbose_name='Giờ kết thúc')
    planned_teacher = models.ForeignKey('teachers.Teacher', null=True, blank=True, on_delete=models.SET_NULL, related_name='planned_sessions', verbose_name='GV dự kiến')
    actual_teacher = models.ForeignKey('teachers.Teacher', null=True, blank=True, on_delete=models.SET_NULL, related_name='actual_sessions', verbose_name='GV thực tế')
    planned_content = models.TextField(blank=True, verbose_name='Nội dung dự kiến')
    actual_content = models.TextField(blank=True, verbose_name='Nội dung thực tế')
    material_url = models.URLField(blank=True, verbose_name='Link tài liệu')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='SCHEDULED', verbose_name='Trạng thái')
    note = models.TextField(blank=True, verbose_name='Ghi chú')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    history = HistoricalRecords()

    class Meta:
        verbose_name = 'Buổi học'
        verbose_name_plural = 'Buổi học'
        ordering = ['class_obj', 'session_number']
        unique_together = ['class_obj', 'session_number']

    def __str__(self):
        return f"{self.class_obj} - Buổi {self.session_number}"

    def clean(self):
        super().clean()
        if self.start_time and self.end_time and self.start_time >= self.end_time:
            raise ValidationError('Giờ kết thúc phải sau giờ bắt đầu.')

    def save(self, *args, **kwargs):
        if self.class_obj_id and not self.planned_teacher_id:
            self.planned_teacher = self.class_obj.main_teacher
        if self.status == 'COMPLETED' and not self.actual_teacher_id:
            self.actual_teacher = self.planned_teacher
        self.full_clean()
        super().save(*args, **kwargs)
