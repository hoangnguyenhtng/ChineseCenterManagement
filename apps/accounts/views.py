from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q, Sum
from django.shortcuts import render

from apps.academics.models import Class, ClassEnrollment, Student
from apps.crm.models import Lead
from apps.finance.models import Invoice, Payment
from apps.teachers.models import Teacher


@login_required
def dashboard_view(request):
    """Dashboard theo vai trò, không làm lộ dữ liệu tài chính ngoài phạm vi."""
    role = request.user.role
    can_view_admissions = role in {"OWNER", "ADMIN", "ADMISSION"}
    can_view_training = role in {"OWNER", "ADMIN", "TRAINING"}
    can_view_finance = role in {"OWNER", "ADMIN", "ACCOUNTING"}
    can_view_teachers = role in {"OWNER", "ADMIN", "TRAINING"}

    context = {
        "can_view_admissions": can_view_admissions,
        "can_view_training": can_view_training,
        "can_view_finance": can_view_finance,
        "can_view_teachers": can_view_teachers,
        "active_students": Student.objects.filter(status="ACTIVE").count()
        if (can_view_training or can_view_admissions or can_view_finance)
        else 0,
        "active_classes": Class.objects.filter(status="IN_PROGRESS").count()
        if (can_view_training or can_view_teachers)
        else 0,
        "active_teachers": Teacher.objects.filter(status="ACTIVE").count()
        if can_view_teachers
        else 0,
    }

    if can_view_admissions:
        total_leads = Lead.objects.count()
        converted_leads = Lead.objects.filter(status="CONVERTED").count()
        context.update(
            {
                "total_leads": total_leads,
                "converted_leads": converted_leads,
                "conversion_rate": round(converted_leads * 100 / total_leads)
                if total_leads
                else 0,
                "recent_leads": Lead.objects.select_related("owner").order_by(
                    "-created_at"
                )[:5],
            }
        )

    if can_view_finance:
        context.update(
            {
                "total_revenue": Payment.objects.filter(status="CONFIRMED").aggregate(
                    total=Sum("amount")
                )["total"]
                or 0,
                "total_overdue": Invoice.objects.filter(status="OVERDUE").aggregate(
                    total=Sum("balance")
                )["total"]
                or 0,
                "overdue_invoices": Invoice.objects.filter(status="OVERDUE").count(),
                "recent_payments": Payment.objects.filter(
                    status="CONFIRMED"
                ).select_related("student").order_by("-paid_at")[:5],
            }
        )

    if can_view_training:
        context["current_classes"] = (
            Class.objects.filter(status__in=["IN_PROGRESS", "OPEN", "RECRUITING"])
            .select_related("course", "main_teacher")
            .annotate(
                student_count=Count(
                    "enrollments",
                    filter=Q(enrollments__status="ACTIVE"),
                )
            )
            .order_by("start_date")[:5]
        )
    elif role == "TEACHER":
        context["personal_classes"] = (
            Class.objects.filter(
                main_teacher__account=request.user,
                status__in=["IN_PROGRESS", "OPEN"],
            )
            .select_related("course")
            .annotate(
                student_count=Count(
                    "enrollments",
                    filter=Q(enrollments__status="ACTIVE"),
                )
            )
            .order_by("start_date")[:5]
        )
    elif role == "STUDENT":
        context["personal_enrollments"] = (
            ClassEnrollment.objects.filter(
                student__account=request.user,
                status__in=["ACTIVE", "TRIAL", "WAITING_CLASS"],
            )
            .select_related("class_obj", "class_obj__course", "class_obj__main_teacher")
            .order_by("-enroll_date")[:5]
        )

    return render(request, "dashboard.html", context)
