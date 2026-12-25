from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import F
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_GET, require_http_methods

from accounts.roles import OFFICER, role_required
from applications.selectors import (
    applications_query,
    chosen_application,
    search_application,
)
from core.utils import page, record_id

from . import services
from .forms import PaymentForm
from .models import Payment


@role_required(OFFICER)
@require_http_methods(["GET", "POST"])
def payments(request):
    qs = search_application(request.GET.get("q", ""), applications_query())
    status = request.GET.get("status")
    if status == "Paid":
        qs = qs.filter(total_paid__gte=F("required_fee"))
    if status == "Unpaid":
        qs = qs.filter(total_paid__lt=F("required_fee"))
    p = page(request, qs)
    a = chosen_application(
        request.POST.get("application")
        if request.method == "POST"
        else request.GET.get("application")
    )
    if request.method == "GET" and a is None:
        a = next(iter(p.object_list), None)
    form = PaymentForm(
        request.POST if request.method == "POST" else None,
        initial={"amount": a.balance if a else None},
    )
    if request.method == "POST" and form.is_valid():
        if not a:
            form.add_error(None, "Select an application.")
        else:
            try:
                pay = services.record_payment(a.pk, form.cleaned_data["amount"])
            except ValidationError as e:
                form.add_error(None, e)
            else:
                messages.success(request, "Payment recorded.")
                return redirect(
                    reverse("payments") + f"?application={a.pk}&receipt={pay.pk}"
                )
    receipt = None
    if a:
        r = request.GET.get("receipt", "")
        receipt = (
            get_object_or_404(a.payments, pk=record_id(r))
            if record_id(r) is not None
            else a.payments.first()
        )
    return render(
        request,
        "payments/payments.html",
        {
            "title": "Payment Management",
            "page": p,
            "selected": a,
            "form": form,
            "receipt": receipt,
        },
    )


@role_required(OFFICER)
@require_GET
def receipt(request, pk):
    p = get_object_or_404(
        Payment.objects.select_related(
            "application__person", "application__license_class"
        ),
        pk=pk,
    )
    return render(
        request, "payments/receipt.html", {"title": f"Receipt #{p.pk}", "payment": p}
    )
