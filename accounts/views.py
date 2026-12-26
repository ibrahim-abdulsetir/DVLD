from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib.auth.views import LoginView
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Exists, OuterRef, Q, Value
from django.db.models.functions import Concat
from django.shortcuts import redirect, render
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from accounts.roles import ADMIN, EXAMINER, OFFICER, ROLES, role_of, role_required
from core.utils import page
from core.views import edit_form
from examinations.models import TestAppointment

from . import services
from .forms import EmployeeForm, LoginForm


class StaffLogin(LoginView):
    template_name = "accounts/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True


@login_required
@require_GET
def home(request):
    dest = {ADMIN: "dashboard", OFFICER: "people", EXAMINER: "appointments"}.get(
        role_of(request.user)
    )
    if not dest:
        raise PermissionDenied
    return redirect(dest)


@role_required(ADMIN)
@require_GET
def employees(request):
    qs = (
        User.objects.filter(Q(groups__name__in=ROLES) | Q(is_superuser=True))
        .distinct()
        .prefetch_related("groups")
        .annotate(
            has_assigned_tests=Exists(
                TestAppointment.objects.filter(examiner_id=OuterRef("pk"))
            )
        )
        .order_by("username")
    )
    q = request.GET.get("q", "").strip()
    if q:
        qs = qs.annotate(
            display_name=Concat("first_name", Value(" "), "last_name")
        ).filter(Q(username__icontains=q) | Q(display_name__icontains=q))
    if request.GET.get("role") in ROLES:
        qs = qs.filter(groups__name=request.GET["role"])
    if request.GET.get("status") in ("Active", "Inactive"):
        qs = qs.filter(is_active=request.GET["status"] == "Active")
    p = page(request, qs)
    for u in p.object_list:
        u.dvld_role = role_of(u) or next(
            (g.name for g in u.groups.all() if g.name in ROLES), "—"
        )
        u.protected = u == request.user or u.is_superuser
    return render(
        request,
        "accounts/employees.html",
        {"title": "Employee Management", "page": p, "roles": ROLES},
    )


@role_required(ADMIN)
@require_http_methods(["GET", "POST"])
def employee_form(request, pk=None):
    instance = services.employee_target(request.user, pk) if pk else User()
    form = EmployeeForm(
        request.POST if request.method == "POST" else None, instance=instance
    )

    def save(f):
        return services.save_employee(
            f.save(commit=False), f.cleaned_data["role"], f.cleaned_data.get("password")
        )

    return edit_form(
        request, form, "Edit employee" if pk else "Add employee", "employees", save
    )


@role_required(ADMIN)
@require_POST
def employee_toggle(request, pk):
    services.set_active(request.user, pk, request.POST.get("active"))
    messages.success(request, "Employee status updated.")
    return redirect("employees")


@role_required(ADMIN)
@require_POST
def employee_delete(request, pk):
    try:
        services.delete_employee(request.user, pk)
    except ValidationError as error:
        messages.error(request, " ".join(error.messages))
    else:
        messages.success(request, "Employee account deleted.")
    return redirect("employees")
