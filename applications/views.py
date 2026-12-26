from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from accounts.roles import OFFICER, role_required
from core.utils import page, record_id
from core.views import edit_form
from licensing.models import License

from .forms import ApplicationForm
from .models import Application, STATUSES
from .selectors import applications_query, search_application
from . import services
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
    if selected:
        selected.can_delete_draft = (
            selected.status == "Pending"
            and not selected.payments.exists()
            and not selected.appointments.exists()
            and not License.objects.filter(application=selected).exists()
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
def application_form(request, pk=None):
    instance = (
        get_object_or_404(Application.objects.select_related("person"), pk=pk)
        if pk
        else None
    )
    initial = {
        "person": request.GET.get("person"),
        "application_date": timezone.localdate(),
    }
    f = ApplicationForm(
        request.POST if request.method == "POST" else None,
        initial=initial,
        instance=instance,
    )

    def save(form):
        return services.update_empty_pending(
            pk,
            person=form.cleaned_data["person"],
            license_class=form.cleaned_data["license_class"],
            application_date=form.cleaned_data["application_date"],
            required_fee=form.cleaned_data["required_fee"],
        )

    return edit_form(
        request,
        f,
        "Edit application" if pk else "New application",
        "applications",
        save=save if pk else None,
        success="Application updated." if pk else "Saved successfully.",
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


@role_required(OFFICER)
@require_POST
def delete_application(request, pk):
    try:
        services.delete_empty_pending(pk)
    except ValidationError as error:
        messages.error(request, " ".join(error.messages))
    else:
        messages.success(request, "Empty draft application deleted.")
    return redirect("applications")
