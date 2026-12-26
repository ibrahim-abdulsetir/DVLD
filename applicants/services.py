from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models.deletion import RestrictedError
from django.shortcuts import get_object_or_404

from .models import Person


@transaction.atomic
def delete_person(person_id):
    person = get_object_or_404(Person.objects.select_for_update(), pk=person_id)
    if person.applications.exists():
        raise ValidationError(
            "This applicant has applications and cannot be deleted."
        )
    try:
        person.delete()
    except (IntegrityError, RestrictedError) as error:
        raise ValidationError(
            "This applicant has related records and cannot be deleted."
        ) from error
