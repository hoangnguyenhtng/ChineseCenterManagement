from django.db import models
from django.conf import settings

class AuditLog(models.Model):
    ACTION_CHOICES = [
        ('CREATE', 'Tạo mới'),
        ('UPDATE', 'Cập nhật'),
        ('DELETE', 'Xóa'),
        ('VIEW', 'Xem'),
        ('EXPORT', 'Xuất dữ liệu'),
        ('LOGIN', 'Đăng nhập'),
        ('LOGOUT', 'Đăng xuất'),
        ('APPROVE', 'Phê duyệt'),
        ('REJECT', 'Từ chối'),
        ('CONFIRM', 'Xác nhận'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='Người thực hiện'
    )
    action = models.CharField(max_length=20, choices=ACTION_CHOICES, verbose_name='Hành động')
    model_name = models.CharField(max_length=100, verbose_name='Loại đối tượng')
    object_id = models.CharField(max_length=50, blank=True, verbose_name='Mã đối tượng')
    object_repr = models.CharField(max_length=200, blank=True, verbose_name='Mô tả đối tượng')
    old_data = models.JSONField(null=True, blank=True, verbose_name='Dữ liệu trước')
    new_data = models.JSONField(null=True, blank=True, verbose_name='Dữ liệu sau')
    reason = models.TextField(blank=True, verbose_name='Lý do')
    ip_address = models.GenericIPAddressField(null=True, blank=True, verbose_name='Địa chỉ IP')
    user_agent = models.TextField(blank=True, verbose_name='Trình duyệt')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Thời gian')

    class Meta:
        verbose_name = 'Nhật ký'
        verbose_name_plural = 'Nhật ký'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'created_at']),
            models.Index(fields=['model_name', 'object_id']),
        ]

    def __str__(self):
        return f"{self.action} - {self.model_name} - {self.created_at}"

def log_action(user, action, model_name, object_id='', object_repr='', old_data=None, new_data=None, reason='', request=None):
    ip_address = None
    user_agent = ''
    if request:
        ip_address = request.META.get('REMOTE_ADDR')
        user_agent = request.META.get('HTTP_USER_AGENT', '')

    return AuditLog.objects.create(
        user=user if user and user.is_authenticated else None,
        action=action,
        model_name=model_name,
        object_id=str(object_id),
        object_repr=object_repr,
        old_data=old_data,
        new_data=new_data,
        reason=reason,
        ip_address=ip_address,
        user_agent=user_agent
    )
