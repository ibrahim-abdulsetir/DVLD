from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied

ADMIN = "Administrator"
OFFICER = "Licensing Officer"
EXAMINER = "Examiner"
ROLES = (ADMIN, OFFICER, EXAMINER)
NAV = {
    ADMIN: [
        ("dashboard", "Dashboard"),
        ("employees", "Employee Management"),
        ("classes", "License Classes"),
        ("reports", "Reports"),
    ],
    OFFICER: [
        ("people", "Applicants"),
        ("applications", "Applications"),
        ("schedule", "Test Scheduling"),
        ("payments", "Payments"),
        ("issuance", "License Issuance"),
    ],
    EXAMINER: [("appointments", "Assigned Appointments"), ("results", "Test Results")],
}


def role_of(user):
    if not user.is_authenticated or not user.is_active:
        return None
    groups = list(user.groups.filter(name__in=ROLES).values_list("name", flat=True))
    if len(groups) == 1:
        return groups[0]
    if not groups and user.is_superuser:
        return ADMIN
    return None


def role_required(role):
    def decorator(view):
        @login_required
        @wraps(view)
        def wrapped(request, *args, **kwargs):
            if role_of(request.user) != role:
                raise PermissionDenied
            return view(request, *args, **kwargs)

        return wrapped

    return decorator


def navigation(request):
    role = role_of(request.user)
    return {"role": role, "nav_items": NAV.get(role, [])}
