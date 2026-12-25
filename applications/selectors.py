from decimal import Decimal

from django.db.models import DecimalField, Q, Sum, Value
from django.db.models.functions import Coalesce
from django.shortcuts import get_object_or_404

from core.utils import record_id

from .models import Application


def applications_query():
    return (
        Application.objects.select_related("person", "license_class")
        .annotate(
            total_paid=Coalesce(
                Sum("payments__amount"),
                Value(Decimal("0.00")),
                output_field=DecimalField(max_digits=14, decimal_places=2),
            )
        )
        .order_by("-application_id")
    )


def search_application(q, qs):
    q = q.strip()
    if q:
        f = Q(person__full_name__icontains=q)
        if record_id(q.removeprefix("#")) is not None:
            f |= Q(pk=record_id(q.removeprefix("#")))
        qs = qs.filter(f)
    return qs


def chosen_application(value, queryset=None):
    if record_id(value) is not None:
        return get_object_or_404(
            queryset if queryset is not None else applications_query(),
            pk=record_id(value),
        )
    return None
