from django.db import models
from django.conf import settings
from apps.code_generator import generate_code

class NotificationTemplate(models.Model):
    CHANNEL_CHOICES = [
        ('EMAIL', 'Email'),
        ('IN_APP', 'Trong hệ thống'),
        ('BOTH', 'Cả hai'),
    ]

    code = models.CharField(max_length=50, unique=True, blank=True, editable=False, verbose_name='Mã mẫu', help_text='Tự động tạo khi lưu.')
    name = models.CharField(max_length=200, verbose_name='Tên mẫu')
    channel = models.CharField(max_length=20, choices=CHANNEL_CHOICES, default='BOTH', verbose_name='Kênh thông báo')
    subject_template = models.CharField(max_length=200, verbose_name='Mẫu tiêu đề')
    body_template = models.TextField(verbose_name='Mẫu nội dung')
    is_active = models.BooleanField(default=True, verbose_name='Đang hoạt động')

    class Meta:
        verbose_name = 'Mẫu thông báo'
        verbose_name_plural = 'Mẫu thông báo'

    def __str__(self):
        return f"{self.code} - {self.name}"

    def save(self, *args, **kwargs):
        if not self.code:
            self.code = generate_code(NotificationTemplate, 'TB')
        super().save(*args, **kwargs)

class Notification(models.Model):
    TYPE_CHOICES = [
        ('INFO', 'Thông tin'),
        ('WARNING', 'Cảnh báo'),
        ('SUCCESS', 'Thành công'),
        ('ERROR', 'Lỗi'),
        ('REMINDER', 'Nhắc nhở'),
    ]

    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications', verbose_name='Người nhận')
    title = models.CharField(max_length=200, verbose_name='Tiêu đề')
    message = models.TextField(verbose_name='Nội dung')
    notification_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default='INFO', verbose_name='Loại thông báo')
    is_read = models.BooleanField(default=False, verbose_name='Đã đọc')
    link = models.CharField(max_length=500, blank=True, verbose_name='Đường dẫn')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Ngày tạo')

    class Meta:
        verbose_name = 'Thông báo'
        verbose_name_plural = 'Thông báo'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.recipient} - {self.title}"
