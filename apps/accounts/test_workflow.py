import re
from datetime import date
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.academics.models import (
    Class,
    ClassEnrollment,
    Course,
    HSKLevel,
    Student,
)
from apps.crm.models import ContactHistory, Lead, PlacementTest, TrialRegistration
from apps.crm.services import convert_lead_to_student
from apps.finance.models import Invoice, Payment, PaymentAllocation, Refund
from apps.learning.models import Attendance
from apps.notifications.models import NotificationTemplate
from apps.teachers.models import Teacher, TeacherAssignment, TeacherAvailability

from .models import User


class AutomaticCodeTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_superuser(
            username="workflow-admin",
            password="password-123",
            full_name="Quản trị quy trình",
            role="ADMIN",
        )
        cls.level = HSKLevel.objects.create(level=1, name="HSK 1")

    def test_all_business_codes_are_generated_and_existing_code_is_preserved(self):
        lead_one = Lead.objects.create(
            full_name="Lead Một",
            phone="0901000001",
            source="WEBSITE",
        )
        lead_two = Lead.objects.create(
            full_name="Lead Hai",
            phone="0901000002",
            source="ZALO",
        )
        explicit_lead = Lead.objects.create(
            code="LD-CU-GIU-NGUYEN",
            full_name="Lead Cũ",
            phone="0901000003",
            source="OTHER",
        )
        student = Student.objects.create(
            full_name="Học viên",
            phone="0902000001",
        )
        course = Course.objects.create(
            name="Khóa HSK 1",
            hsk_level=self.level,
            total_sessions=24,
            tuition_total=Decimal("6000000"),
            monthly_fee=Decimal("2000000"),
        )
        teacher = Teacher.objects.create(
            full_name="Giáo viên",
            phone="0903000001",
        )
        class_obj = Class.objects.create(
            name="Lớp HSK 1 tối",
            course=course,
            main_teacher=teacher,
        )
        invoice = Invoice.objects.create(
            student=student,
            period="2026-07",
            original_amount=Decimal("2000000"),
            amount_due=Decimal("2000000"),
            due_date=date(2026, 7, 5),
            created_by=self.user,
        )
        payment = Payment.objects.create(
            student=student,
            amount=Decimal("2000000"),
            paid_at=timezone.now(),
            method="BANK_TRANSFER",
            created_by=self.user,
        )
        refund = Refund.objects.create(
            student=student,
            invoice=invoice,
            original_payment=payment,
            amount=Decimal("500000"),
            reason="Kiểm thử hoàn tiền",
        )
        notification_template = NotificationTemplate.objects.create(
            name="Nhắc học phí",
            subject_template="Thông báo học phí",
            body_template="Nội dung kiểm thử",
        )

        expected_patterns = {
            lead_one.code: r"^LD-\d{6}-\d{4}$",
            student.code: r"^HV-\d{6}-\d{4}$",
            course.code: r"^KH-\d{4}$",
            class_obj.code: r"^LOP-\d{6}-\d{4}$",
            teacher.code: r"^GV-\d{4}$",
            invoice.code: r"^HD-\d{6}-\d{4}$",
            payment.code: r"^TT-\d{6}-\d{4}$",
            refund.code: r"^HT-\d{6}-\d{4}$",
            notification_template.code: r"^TB-\d{4}$",
        }
        for code, pattern in expected_patterns.items():
            with self.subTest(code=code):
                self.assertRegex(code, pattern)

        self.assertNotEqual(lead_one.code, lead_two.code)
        self.assertEqual(explicit_lead.code, "LD-CU-GIU-NGUYEN")


class AdmissionEndToEndWorkflowTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="admission",
            password="password-123",
            full_name="Nhân viên tuyển sinh",
            role="ADMISSION",
            is_staff=True,
        )
        level = HSKLevel.objects.create(level=1, name="HSK 1")
        course = Course.objects.create(
            name="Khóa giao tiếp HSK 1",
            hsk_level=level,
            total_sessions=24,
            tuition_total=Decimal("6000000"),
            monthly_fee=Decimal("2000000"),
        )
        teacher = Teacher.objects.create(
            full_name="Giáo viên kiểm thử",
            phone="0904000001",
        )
        self.class_obj = Class.objects.create(
            name="Lớp kiểm thử đầu-cuối",
            course=course,
            main_teacher=teacher,
            status="RECRUITING",
        )

    def test_lead_to_confirmed_payment_flow(self):
        lead = Lead.objects.create(
            full_name="Nguyễn Văn Kiểm Thử",
            phone="0905000001",
            email="e2e@example.com",
            birth_year=2000,
            source="FACEBOOK",
            owner=self.user,
            status="NEW",
        )
        self.assertTrue(re.match(r"^LD-\d{6}-\d{4}$", lead.code))

        ContactHistory.objects.create(
            lead=lead,
            contacted_by=self.user,
            contact_type="CALL",
            content="Tư vấn nhu cầu học HSK 1",
            result="Đồng ý làm bài test",
        )
        lead.status = "TEST_SCHEDULED"
        lead.save()

        PlacementTest.objects.create(
            lead=lead,
            test_date=timezone.now(),
            tester=self.user,
            total_score=Decimal("65"),
            recommended_level="HSK1",
        )
        TrialRegistration.objects.create(
            lead=lead,
            trial_class=self.class_obj,
            trial_date=timezone.now(),
            status="ATTENDED",
            fit_level="GOOD",
        )

        student = convert_lead_to_student(lead, self.user)
        converted_again = convert_lead_to_student(lead, self.user)
        self.assertEqual(student.pk, converted_again.pk)
        self.assertIsNone(student.date_of_birth)
        self.assertIn("Năm sinh khai báo: 2000", student.note)
        self.assertEqual(Lead.objects.get(pk=lead.pk).status, "CONVERTED")

        enrollment = ClassEnrollment.objects.create(
            student=student,
            class_obj=self.class_obj,
            status="ACTIVE",
            approved_by=self.user,
        )
        invoice = Invoice.objects.create(
            student=student,
            enrollment=enrollment,
            class_obj=self.class_obj,
            period="2026-07",
            original_amount=Decimal("2000000"),
            amount_due=Decimal("2000000"),
            due_date=date(2026, 7, 5),
            status="DUE",
            created_by=self.user,
        )
        payment = Payment.objects.create(
            student=student,
            amount=Decimal("2000000"),
            paid_at=timezone.now(),
            method="BANK_TRANSFER",
            status="CONFIRMED",
            confirmed_by=self.user,
            confirmed_at=timezone.now(),
            created_by=self.user,
        )
        allocation = PaymentAllocation.objects.create(
            payment=payment,
            invoice=invoice,
            amount=payment.amount,
        )

        self.assertEqual(allocation.amount, invoice.amount_due)
        invoice.refresh_from_db()
        self.assertEqual(invoice.amount_paid, Decimal("2000000"))
        self.assertEqual(invoice.balance, Decimal("0"))
        self.assertEqual(invoice.status, "PAID")
        self.assertRegex(student.code, r"^HV-\d{6}-\d{4}$")
        self.assertRegex(invoice.code, r"^HD-\d{6}-\d{4}$")
        self.assertRegex(payment.code, r"^TT-\d{6}-\d{4}$")


class OperationalWorkflowTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_superuser(
            username="operations-admin",
            password="password-123",
            full_name="Quản trị vận hành",
            role="ADMIN",
        )
        level = HSKLevel.objects.create(level=1, name="HSK 1")
        course = Course.objects.create(
            name="Khóa vận hành",
            hsk_level=level,
            total_sessions=20,
            tuition_total=Decimal("5000000"),
            monthly_fee=Decimal("2000000"),
        )
        self.teacher = Teacher.objects.create(
            full_name="Giáo viên vận hành",
            phone="0910000001",
        )
        self.class_obj = Class.objects.create(
            name="Lớp vận hành",
            course=course,
            main_teacher=self.teacher,
            max_students=1,
            status="RECRUITING",
        )

    def test_lead_status_advances_from_real_activities_without_regression(self):
        lead = Lead.objects.create(
            full_name="Lead vận hành",
            phone="0910000002",
            source="WEBSITE",
        )
        ContactHistory.objects.create(
            lead=lead,
            contacted_by=self.user,
            contact_type="CALL",
            content="Đã tư vấn",
        )
        lead.refresh_from_db()
        self.assertEqual(lead.status, "CONTACTED")

        PlacementTest.objects.create(
            lead=lead,
            test_date=timezone.now(),
            tester=self.user,
            total_score=Decimal("70"),
        )
        lead.refresh_from_db()
        self.assertEqual(lead.status, "TESTED")

        trial = TrialRegistration.objects.create(
            lead=lead,
            trial_class=self.class_obj,
            trial_date=timezone.now(),
            status="ATTENDED",
        )
        lead.refresh_from_db()
        self.assertEqual(lead.status, "TRIAL_COMPLETED")

        trial.status = "REGISTERED"
        trial.save()
        lead.refresh_from_db()
        self.assertEqual(lead.status, "TRIAL_COMPLETED")

    def test_enrollment_activates_student_and_blocks_class_over_capacity(self):
        first_student = Student.objects.create(
            full_name="Học viên thứ nhất",
            phone="0910000003",
        )
        second_student = Student.objects.create(
            full_name="Học viên thứ hai",
            phone="0910000004",
        )
        self.assertEqual(first_student.status, "WAITING_CLASS")

        ClassEnrollment.objects.create(
            student=first_student,
            class_obj=self.class_obj,
            status="ACTIVE",
            approved_by=self.user,
        )
        first_student.refresh_from_db()
        self.assertEqual(first_student.status, "ACTIVE")

        with self.assertRaises(ValidationError):
            ClassEnrollment.objects.create(
                student=second_student,
                class_obj=self.class_obj,
                status="ACTIVE",
                approved_by=self.user,
            )

    def test_attendance_list_is_generated_for_active_students(self):
        student = Student.objects.create(
            full_name="Học viên điểm danh",
            phone="0910000005",
        )
        ClassEnrollment.objects.create(
            student=student,
            class_obj=self.class_obj,
            status="ACTIVE",
            approved_by=self.user,
        )
        session = self.class_obj.sessions.create(
            session_number=1,
            study_date=timezone.localdate(),
            start_time="18:00",
            end_time="19:30",
        )
        self.assertEqual(session.planned_teacher, self.teacher)

        self.client.force_login(self.user)
        response = self.client.post(
            reverse("admin:academics_classsession_changelist"),
            {
                "action": "create_attendance_list",
                "_selected_action": [session.pk],
            },
        )
        self.assertEqual(response.status_code, 302)
        attendance = Attendance.objects.get(session=session, student=student)
        self.assertEqual(attendance.status, "PRESENT")
        self.assertEqual(attendance.updated_by, self.user)

    def test_teacher_schedule_and_assignment_are_kept_consistent(self):
        TeacherAvailability.objects.create(
            teacher=self.teacher,
            day_of_week=0,
            start_time="18:00",
            end_time="20:00",
        )
        with self.assertRaises(ValidationError):
            TeacherAvailability.objects.create(
                teacher=self.teacher,
                day_of_week=0,
                start_time="19:00",
                end_time="21:00",
            )

        replacement = Teacher.objects.create(
            full_name="Giáo viên thay thế",
            phone="0910000006",
            hourly_rate=Decimal("350000"),
        )
        assignment = TeacherAssignment.objects.create(
            teacher=replacement,
            class_obj=self.class_obj,
            role="MAIN",
            start_date=timezone.localdate(),
            status="CONFIRMED",
            approved_by=self.user,
        )
        self.assertEqual(assignment.rate_snapshot, Decimal("350000"))
        self.class_obj.refresh_from_db()
        self.assertEqual(self.class_obj.main_teacher, replacement)
