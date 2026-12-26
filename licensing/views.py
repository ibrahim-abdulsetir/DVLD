from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from accounts.roles import ADMIN, OFFICER, role_required
from applications.selectors import applications_query, chosen_application
from core.utils import page
from core.views import edit_form

from . import services
from .forms import LicenseClassForm
from .models import CLASSES, LicenseClass


@role_required(ADMIN)
@require_GET
def classes(request):
    qs = LicenseClass.objects.all()
    q = request.GET.get("q", "").strip().lower()
    if q:
        qs = qs.filter(
            class_name__in=[
                c for c, label in CLASSES if q in c.lower() or q in label.lower()
            ]
        )
    return render(
        request,
        "licensing/classes.html",
        {"title": "License Classes Management", "page": page(request, qs)},
    )


@role_required(ADMIN)
@require_http_methods(["GET", "POST"])
def class_form(request, pk=None):
    instance = get_object_or_404(LicenseClass, pk=pk) if pk else None
    f = LicenseClassForm(
        request.POST if request.method == "POST" else None, instance=instance
    )
    return edit_form(
        request,
        f,
        "Edit license class" if pk else "Add license class",
        "classes",
        class_form=True,
    )


@role_required(ADMIN)
@require_POST
def class_delete(request, pk):
    try:
        services.delete_unused_class(pk)
    except ValidationError as error:
        messages.error(request, " ".join(error.messages))
    else:
        messages.success(request, "Unused license class deleted.")
    return redirect("classes")


@role_required(OFFICER)
@require_http_methods(["GET", "POST"])
def issuance(request):
    a = chosen_application(
        request.POST.get("application")
        if request.method == "POST"
        else request.GET.get("application")
    )
    if request.method == "POST":
        if not a:
            messages.error(request, "Select an application.")
        else:
            try:
                lic = services.issue_license(a.pk)
            except ValidationError as e:
                messages.error(request, " ".join(e.messages))
            else:
                messages.success(request, f"License #{lic.pk} issued.")
                return redirect(reverse("issuance") + f"?application={a.pk}")
    choices = applications_query().order_by("-application_id")
    details = services.issuance_details(a)
    return render(
        request,
        "licensing/issuance.html",
        {
            "title": "License Issuance",
            "choices": choices,
            "selected": a,
            "today": timezone.localdate(),
            **details,
        },
    )
