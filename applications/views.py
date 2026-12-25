from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from accounts.roles import OFFICER, role_required
from core.utils import page, record_id
from core.views import edit_form

from .forms import ApplicationForm
from .models import STATUSES
from .selectors import applications_query, search_application
from .services import cancel_pending


@role_required(OFFICER)
@require_GET
def applications(request):
    qs = search_application(request.GET.get("q", ""), applications_query())
    if request.GET.get("status") in dict(STATUSES):
        qs = qs.filter(status=request.GET["status"])
    p = page(request, qs)
    selected = (
        get_object_or_404(
            applications_query(), pk=record_id(request.GET.get("selected"))
        )
        if record_id(request.GET.get("selected")) is not None
        else next(iter(p.object_list), None)
    )
    return render(
        request,
        "applications/applications.html",
        {
            "title": "Application Management",
            "page": p,
            "selected": selected,
            "statuses": dict(STATUSES),
        },
    )


@role_required(OFFICER)
@require_http_methods(["GET", "POST"])
def application_form(request):
    initial = {
        "person": request.GET.get("person"),
        "application_date": timezone.localdate(),
    }
    f = ApplicationForm(
        request.POST if request.method == "POST" else None, initial=initial
    )
    return edit_form(
        request,
        f,
        "New application",
        "applications",
        redirect_to=lambda a: reverse("applications") + f"?selected={a.pk}",
    )


@role_required(OFFICER)
@require_POST
def cancel_application(request, pk):
    try:
        cancel_pending(pk)
    except ValidationError as error:
        messages.error(request, " ".join(error.messages))
    else:
        messages.success(request, "Application cancelled.")
    return redirect(reverse("applications") + f"?selected={pk}")
