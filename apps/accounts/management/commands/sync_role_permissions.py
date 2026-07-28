from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand

from apps.accounts.models import User


ROLE_PERMISSION_RULES = {
    "OWNER": {"all": True},
    "ADMIN": {"all": True},
    "ADMISSION": {
        "apps": {"crm"},
        "specific": {
            "academics.add_student",
            "academics.change_student",
            "academics.view_student",
            "academics.view_class",
            "academics.view_course",
            "teachers.view_teacher",
        },
    },
    "TRAINING": {
        "apps": {"academics", "learning", "teachers", "documents"},
        "specific": set(),
    },
    "ACCOUNTING": {
        "apps": {"finance"},
        "specific": {
            "academics.view_student",
            "academics.view_class",
            "academics.view_classenrollment",
            "academics.view_course",
        },
    },
}


class Command(BaseCommand):
    help = "Tạo nhóm quyền và đồng bộ người dùng theo trường role."

    def handle(self, *args, **options):
        managed_group_names = [f"ROLE_{role}" for role in ROLE_PERMISSION_RULES]
        groups = {}

        for role, rules in ROLE_PERMISSION_RULES.items():
            group, _ = Group.objects.get_or_create(name=f"ROLE_{role}")
            if rules.get("all"):
                permissions = Permission.objects.all()
            else:
                permissions = Permission.objects.filter(
                    content_type__app_label__in=rules["apps"]
                )
                specific = rules["specific"]
                if specific:
                    app_labels = {item.split(".", 1)[0] for item in specific}
                    code_names = {item.split(".", 1)[1] for item in specific}
                    permissions = permissions | Permission.objects.filter(
                        content_type__app_label__in=app_labels,
                        codename__in=code_names,
                    )
            group.permissions.set(permissions.distinct())
            groups[role] = group

        users = User.objects.filter(role__in=ROLE_PERMISSION_RULES)
        for user in users:
            user.groups.remove(*Group.objects.filter(name__in=managed_group_names))
            user.groups.add(groups[user.role])
            should_be_staff = user.role in ROLE_PERMISSION_RULES
            if user.is_staff != should_be_staff:
                user.is_staff = should_be_staff
                user.save(update_fields=["is_staff"])

        self.stdout.write(
            self.style.SUCCESS(
                f"Synced {len(groups)} role groups for {users.count()} users."
            )
        )
