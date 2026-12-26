from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models.deletion import RestrictedError
from django.shortcuts import get_object_or_404

from licensing.models import License

from .models import Application


def age_on(birth, day):
    return day.year - birth.year - ((day.month, day.day) < (birth.month, birth.day))


def locked_application(pk):
    return get_object_or_404(Application.objects.select_for_update(), pk=pk)


def pending(a):
    if a.status != "Pending":
        raise ValidationError("Only pending applications can be changed.")


def require_empty_pending(a):
    pending(a)
    if (
        a.payments.exists()
        or a.appointments.exists()
        or License.objects.filter(application=a).exists()
    ):
        raise ValidationError(
            "Applications with payment, test, or license history cannot be edited or deleted."
        )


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


@transaction.atomic
def delete_empty_pending(application_id):
    application = locked_application(application_id)
    require_empty_pending(application)
    try:
        application.delete()
    except (IntegrityError, RestrictedError) as error:
        raise ValidationError(
            "This application has related records and cannot be deleted."
        ) from error


@transaction.atomic
def update_empty_pending(
    application_id, *, person, license_class, application_date, required_fee
):
    application = locked_application(application_id)
    require_empty_pending(application)
    application.person = person
    application.license_class = license_class
    application.application_date = application_date
    application.required_fee = required_fee
    application.save(
        update_fields=["person", "license_class", "application_date", "required_fee"]
    )
    return application
