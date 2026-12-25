from django.core.exceptions import ValidationError
from django.db import transaction
from django.shortcuts import get_object_or_404

from .models import Application


def age_on(birth, day):
    return day.year - birth.year - ((day.month, day.day) < (birth.month, birth.day))


def locked_application(pk):
    return get_object_or_404(Application.objects.select_for_update(), pk=pk)


def pending(a):
    if a.status != "Pending":
        raise ValidationError("Only pending applications can be changed.")


def require_paid(a):
    if not a.is_paid:
        raise ValidationError("The full application fee must be paid first.")


@transaction.atomic
def cancel_pending(application_id):
    application = locked_application(application_id)
    if application.status != "Pending":
        raise ValidationError("Only pending applications can be cancelled.")
    application.status = "Cancelled"
    application.save(update_fields=["status"])
    return application
