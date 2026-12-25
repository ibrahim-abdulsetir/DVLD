from django.db.models import Q
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.views.decorators.http import require_GET, require_http_methods

from accounts.roles import OFFICER, role_required
from core.utils import page, record_id
from core.views import edit_form

from .forms import PersonForm
from .models import Person


@role_required(OFFICER)
@require_GET
def people(request):
    qs = Person.objects.all()
    q = request.GET.get("q", "").strip()
    if q:
        qs = qs.filter(Q(full_name__icontains=q) | Q(national_id__icontains=q))
    p = page(request, qs)
    selected = (
        get_object_or_404(Person, pk=record_id(request.GET.get("selected")))
        if record_id(request.GET.get("selected")) is not None
        else next(iter(p.object_list), None)
    )
    return render(
        request,
        "applicants/people.html",
        {"title": "Applicant Management", "page": p, "selected": selected},
    )


@role_required(OFFICER)
@require_http_methods(["GET", "POST"])
def person_form(request, pk=None):
    instance = get_object_or_404(Person, pk=pk) if pk else None
    f = PersonForm(
        request.POST if request.method == "POST" else None, instance=instance
    )
    return edit_form(
        request,
        f,
        "Edit applicant" if pk else "Add applicant",
        "people",
        redirect_to=lambda p: reverse("people") + f"?selected={p.pk}",
    )
