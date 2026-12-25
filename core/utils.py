from datetime import date

from django.core.paginator import Paginator
from django.utils import timezone


def page(request, qs):
    return Paginator(qs, 10).get_page(request.GET.get("page"))


def record_id(value):
    if (
        not isinstance(value, str)
        or not value.isascii()
        or not value.isdigit()
        or len(value) > 10
    ):
        return None
    n = int(value)
    return n if 0 < n <= 2147483647 else None


def parse_day(value, default=None):
    try:
        return date.fromisoformat(value)
    except (ValueError, TypeError):
        return default if default is not None else timezone.localdate()
