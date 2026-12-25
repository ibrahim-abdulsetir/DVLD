from django.contrib.auth.models import User
from django.db.models import Count, Q
from django.utils import timezone

from accounts.roles import ADMIN, ROLES
from applications.models import Application
from examinations.models import TestAppointment
from licensing.models import LicenseClass


def dashboard_data():
    staff = User.objects.filter(
        Q(groups__name__in=ROLES) | Q(is_superuser=True)
    ).distinct()
    role_rows = []
    for r in ROLES:
        q = Q(groups__name=r)
        if r == ADMIN:
            q |= Q(is_superuser=True) & ~Q(groups__name__in=ROLES)
        users = User.objects.filter(q).distinct()
        role_rows.append(
            {
                "role": r,
                "active": users.filter(is_active=True).count(),
                "inactive": users.filter(is_active=False).count(),
                "total": users.count(),
            }
        )
    today = timezone.localdate()
    metrics = [
        ("Active employees", staff.filter(is_active=True).count()),
        ("License classes", LicenseClass.objects.count()),
        ("Pending applications", Application.objects.filter(status="Pending").count()),
        (
            "Tests scheduled today",
            TestAppointment.objects.filter(
                scheduled_at__date=today, result__isnull=True
            ).count(),
        ),
    ]
    totals = {
        "active": staff.filter(is_active=True).count(),
        "inactive": staff.filter(is_active=False).count(),
        "total": staff.count(),
    }
    return {"metrics": metrics, "roles": role_rows, "totals": totals, "today": today}


def report_rows(start, end):
    interval = Q(
        applications__application_date__gte=start,
        applications__application_date__lte=end,
    )
    rows = []
    for k in LicenseClass.objects.annotate(
        pending=Count(
            "applications", filter=interval & Q(applications__status="Pending")
        ),
        completed=Count(
            "applications", filter=interval & Q(applications__status="Completed")
        ),
        cancelled=Count(
            "applications", filter=interval & Q(applications__status="Cancelled")
        ),
        total=Count("applications", filter=interval),
    ).order_by("class_name"):
        rows.append(
            {
                "code": k.class_name,
                "vehicle": k.get_class_name_display(),
                "pending": k.pending,
                "completed": k.completed,
                "cancelled": k.cancelled,
                "total": k.total,
            }
        )
    totals = {
        k: sum(r[k] for r in rows)
        for k in ("pending", "completed", "cancelled", "total")
    }
    return rows, totals
