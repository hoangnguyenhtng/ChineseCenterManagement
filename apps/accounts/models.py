import json
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils.translation import gettext_lazy as _

class User(AbstractUser):
    ROLE_CHOICES = [
        ('OWNER', 'Chủ trung tâm'),
        ('ADMIN', 'Quản trị viên'),
        ('ADMISSION', 'Tuyển sinh'),
        ('TRAINING', 'Đào tạo'),
        ('ACCOUNTING', 'Kế toán'),
        ('TEACHER', 'Giáo viên'),
        ('STUDENT', 'Học viên'),
    ]

    full_name = models.CharField(max_length=150, verbose_name='Họ và tên')
    phone = models.CharField(max_length=20, blank=True, verbose_name='Số điện thoại')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='STUDENT', verbose_name='Vai trò')
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True, verbose_name='Ảnh đại diện')

    class Meta:
        verbose_name = 'Người dùng'
        verbose_name_plural = 'Người dùng'
        ordering = ['-date_joined']

    def __str__(self):
        return self.full_name or self.username


class SystemConfig(models.Model):
    VALUE_TYPE_CHOICES = [
        ('str', 'Chuỗi'),
        ('int', 'Số nguyên'),
        ('decimal', 'Số thực'),
        ('bool', 'Đúng/Sai'),
        ('json', 'JSON'),
    ]

    key = models.CharField(max_length=100, unique=True, verbose_name='Khóa')
    value = models.TextField(verbose_name='Giá trị')
    value_type = models.CharField(max_length=20, choices=VALUE_TYPE_CHOICES, default='str', verbose_name='Loại dữ liệu')
    description = models.TextField(blank=True, verbose_name='Mô tả')
    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='Người cập nhật')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Thời gian cập nhật')

    class Meta:
        verbose_name = 'Cấu hình hệ thống'
        verbose_name_plural = 'Cấu hình hệ thống'
        ordering = ['key']

    def __str__(self):
        return self.key

    @classmethod
    def get_value(cls, key, default=None):
        try:
            config = cls.objects.get(key=key)
            if config.value_type == 'int':
                return int(config.value)
            elif config.value_type == 'decimal':
                from decimal import Decimal
                return Decimal(config.value)
            elif config.value_type == 'bool':
                return config.value.lower() in ('true', '1', 'yes')
            elif config.value_type == 'json':
                return json.loads(config.value)
            return config.value
        except cls.DoesNotExist:
            return default
        except Exception:
            return default

    @classmethod
    def set_value(cls, key, value, user=None):
        value_type = 'str'
        if isinstance(value, int):
            value_type = 'int'
            value_str = str(value)
        elif isinstance(value, float) or type(value).__name__ == 'Decimal':
            value_type = 'decimal'
            value_str = str(value)
        elif isinstance(value, bool):
            value_type = 'bool'
            value_str = str(value).lower()
        elif isinstance(value, (dict, list)):
            value_type = 'json'
            value_str = json.dumps(value)
        else:
            value_str = str(value)

        config, created = cls.objects.get_or_create(key=key, defaults={
            'value': value_str,
            'value_type': value_type,
            'updated_by': user
        })
        if not created:
            config.value = value_str
            config.value_type = value_type
            if user:
                config.updated_by = user
            config.save()
        return config
