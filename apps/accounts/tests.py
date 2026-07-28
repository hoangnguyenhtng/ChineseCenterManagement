from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from django.core.management import call_command

from apps.academics.models import Student
from apps.finance.models import Invoice, Payment

from .models import User


class AuthenticationFlowTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="owner",
            password="safe-password-123",
            full_name="Chủ trung tâm",
            role="OWNER",
            is_staff=True,
        )

    def test_anonymous_user_is_redirected_to_login(self):
        response = self.client.get(reverse("home"))
        self.assertRedirects(
            response,
            f"{reverse('login')}?next={reverse('home')}",
            fetch_redirect_response=False,
        )

    def test_login_password_change_and_logout_pages_work(self):
        self.assertEqual(self.client.get(reverse("login")).status_code, 200)
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse("password_change")).status_code, 200)
        self.assertEqual(self.client.post(reverse("logout")).status_code, 302)

    def test_dashboard_renders_valid_vietnamese(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("home"))
        self.assertContains(response, "Chủ trung tâm")
        self.assertContains(response, "Tổng quan")
        self.assertNotContains(response, "Quáº")


class DashboardPermissionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user(
            username="owner",
            password="password-123",
            full_name="Chủ trung tâm",
            role="OWNER",
            is_staff=True,
        )
        cls.teacher_user = User.objects.create_user(
            username="teacher",
            password="password-123",
            full_name="Giáo viên",
            role="TEACHER",
        )
        cls.student = Student.objects.create(
            code="HV-TEST",
            full_name="Học viên kiểm thử",
            phone="0900000000",
            status="ACTIVE",
        )
        cls.payment = Payment.objects.create(
            code="PAY-SECRET",
            student=cls.student,
            amount=Decimal("1250000"),
            paid_at=timezone.now() - timedelta(hours=1),
            method="BANK_TRANSFER",
            status="CONFIRMED",
            created_by=cls.owner,
        )

    def test_owner_can_see_financial_summary(self):
        self.client.force_login(self.owner)
        response = self.client.get(reverse("home"))
        self.assertContains(response, "Doanh thu đã xác nhận")
        self.assertContains(response, "PAY-SECRET")

    def test_teacher_cannot_see_financial_data_or_admin_links(self):
        self.client.force_login(self.teacher_user)
        response = self.client.get(reverse("home"))
        self.assertNotContains(response, "Doanh thu đã xác nhận")
        self.assertNotContains(response, "PAY-SECRET")
        self.assertNotContains(response, "/admin/finance/invoice/")


class AdminInterfaceRegressionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_superuser(
            username="admin-regression",
            password="password-123",
            full_name="Quản trị kiểm thử",
            role="ADMIN",
        )

    def setUp(self):
        self.client.force_login(self.admin)

    def test_finance_search_pages_use_valid_student_fields(self):
        search_pages = (
            "admin:finance_invoice_changelist",
            "admin:finance_payment_changelist",
            "admin:finance_refund_changelist",
        )
        for page_name in search_pages:
            with self.subTest(page=page_name):
                response = self.client.get(reverse(page_name), {"q": "học viên"})
                self.assertEqual(response.status_code, 200)

    def test_admin_uses_scoped_stylesheet(self):
        response = self.client.get(reverse("admin:index"))
        self.assertContains(response, "css/admin.css")
        self.assertContains(response, 'dataset.theme = "light"')

    def test_business_code_is_read_only_and_announced_as_automatic(self):
        add_pages = (
            "admin:crm_lead_add",
            "admin:academics_student_add",
            "admin:academics_course_add",
            "admin:academics_class_add",
            "admin:teachers_teacher_add",
            "admin:finance_invoice_add",
            "admin:finance_payment_add",
            "admin:finance_refund_add",
            "admin:notifications_notificationtemplate_add",
        )
        for page_name in add_pages:
            with self.subTest(page=page_name):
                response = self.client.get(reverse(page_name))
                self.assertEqual(response.status_code, 200)
                self.assertNotContains(response, 'name="code"')
                self.assertContains(response, "Tự động tạo sau khi lưu")

    def test_payment_can_be_created_without_proof_file_and_allocated_inline(self):
        student = Student.objects.create(
            full_name="Học viên thanh toán",
            phone="0909900001",
        )
        invoice = Invoice.objects.create(
            student=student,
            period="2026-07",
            original_amount=Decimal("1500000"),
            due_date=timezone.localdate(),
            created_by=self.admin,
        )

        response = self.client.post(
            reverse("admin:finance_payment_add"),
            {
                "student": student.pk,
                "amount": "1500000",
                "paid_at_0": timezone.localdate().strftime("%Y-%m-%d"),
                "paid_at_1": "13:30:00",
                "method": "BANK_TRANSFER",
                "status": "CONFIRMED",
                "bank_ref": "E2E-BANK-REF",
                "note": "",
                "allocations-TOTAL_FORMS": "1",
                "allocations-INITIAL_FORMS": "0",
                "allocations-MIN_NUM_FORMS": "0",
                "allocations-MAX_NUM_FORMS": "1000",
                "allocations-0-invoice": invoice.pk,
                "allocations-0-amount": "1500000",
                "_save": "Lưu",
            },
        )

        self.assertEqual(response.status_code, 302, response.context)
        payment = Payment.objects.get(bank_ref="E2E-BANK-REF")
        self.assertFalse(payment.proof_document)
        self.assertEqual(payment.created_by, self.admin)
        self.assertEqual(payment.confirmed_by, self.admin)
        invoice.refresh_from_db()
        self.assertEqual(invoice.status, "PAID")
        self.assertEqual(invoice.balance, 0)


class RolePermissionTests(TestCase):
    def test_sync_role_permissions_grants_only_expected_modules(self):
        admission = User.objects.create_user(
            username="admission-permission-test",
            password="password-123",
            full_name="Tuyển sinh kiểm thử",
            role="ADMISSION",
        )
        accounting = User.objects.create_user(
            username="accounting-permission-test",
            password="password-123",
            full_name="Kế toán kiểm thử",
            role="ACCOUNTING",
        )

        call_command("sync_role_permissions", verbosity=0)
        admission.refresh_from_db()
        accounting.refresh_from_db()

        self.assertTrue(admission.is_staff)
        self.assertTrue(admission.has_perm("crm.change_lead"))
        self.assertTrue(admission.has_perm("academics.add_student"))
        self.assertFalse(admission.has_perm("finance.change_payment"))

        self.assertTrue(accounting.is_staff)
        self.assertTrue(accounting.has_perm("finance.change_payment"))
        self.assertTrue(accounting.has_perm("academics.view_student"))
        self.assertFalse(accounting.has_perm("crm.change_lead"))
