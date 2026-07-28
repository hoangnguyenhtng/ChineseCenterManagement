import mimetypes

from django.db import models
from django.conf import settings

class Document(models.Model):
    OWNER_TYPE_CHOICES = [
        ('student', 'Học viên'),
        ('class', 'Lớp học'),
        ('teacher', 'Giáo viên'),
        ('lead', 'Lead tuyển sinh'),
        ('invoice', 'Hóa đơn'),
        ('payment', 'Thanh toán'),
        ('other', 'Khác'),
    ]
    CATEGORY_CHOICES = [
        ('CONTRACT', 'Hợp đồng'),
        ('CERTIFICATE', 'Chứng chỉ'),
        ('MATERIAL', 'Tài liệu học'),
        ('PROOF', 'Chứng từ'),
        ('PHOTO', 'Hình ảnh'),
        ('OTHER', 'Khác'),
    ]

    title = models.CharField(max_length=200, verbose_name='Tiêu đề')
    owner_type = models.CharField(max_length=50, choices=OWNER_TYPE_CHOICES, verbose_name='Loại đối tượng')
    owner_id = models.IntegerField(verbose_name='Mã đối tượng')
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES, verbose_name='Danh mục')
    file = models.FileField(upload_to='documents/%Y/%m/', verbose_name='Tệp tin')
    file_name = models.CharField(max_length=255, verbose_name='Tên tệp')
    mime_type = models.CharField(max_length=100, blank=True, verbose_name='Loại MIME')
    file_size = models.IntegerField(default=0, verbose_name='Kích thước (bytes)')
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, verbose_name='Người tải lên')
    note = models.TextField(blank=True, verbose_name='Ghi chú')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Ngày tạo')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Ngày cập nhật')

    class Meta:
        verbose_name = 'Tài liệu'
        verbose_name_plural = 'Tài liệu'
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if self.file:
            self.file_name = self.file.name.rsplit('/', 1)[-1]
            self.file_size = self.file.size
            guessed_type, _ = mimetypes.guess_type(self.file_name)
            self.mime_type = guessed_type or 'application/octet-stream'
        super().save(*args, **kwargs)
