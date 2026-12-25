from django.core.exceptions import ValidationError
from django.db import transaction

from applications.services import locked_application, pending

from .models import Payment


@transaction.atomic
def record_payment(application_id, amount):
    a = locked_application(application_id)
    pending(a)
    if amount <= 0:
        raise ValidationError("Enter a positive amount.")
    if amount > a.balance:
        raise ValidationError("Payment cannot exceed the outstanding fee.")
    return Payment.objects.create(application=a, amount=amount)
