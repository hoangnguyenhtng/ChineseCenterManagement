from django.db import transaction

from apps.academics.models import Student
from .models import Lead


def convert_lead_to_student(lead: Lead, user) -> Student:
    """
    Chuyển đổi lead thành học viên theo cách idempotent.

    Nếu lead đã được chuyển trước đó, trả lại đúng học viên cũ thay vì tạo trùng.
    Mã học viên được model Student tự sinh.
    """
    if lead.status == 'CONVERTED' and lead.converted_student_id:
        return lead.converted_student

    with transaction.atomic():
        locked_lead = Lead.objects.select_for_update().get(pk=lead.pk)
        if locked_lead.status == 'CONVERTED' and locked_lead.converted_student_id:
            return locked_lead.converted_student

        note_parts = [f'Chuyển đổi từ lead {locked_lead.code}']
        if locked_lead.birth_year:
            note_parts.append(f'Năm sinh khai báo: {locked_lead.birth_year}')

        student = Student.objects.create(
            full_name=locked_lead.full_name,
            phone=locked_lead.phone,
            email=locked_lead.email,
            status='WAITING_CLASS',
            note='. '.join(note_parts),
        )

        locked_lead.status = 'CONVERTED'
        locked_lead.converted_student = student
        locked_lead._history_user = user
        locked_lead.save(update_fields=['status', 'converted_student', 'updated_at'])

        lead.status = locked_lead.status
        lead.converted_student = student
        return student
