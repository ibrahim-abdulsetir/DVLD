from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models.deletion import RestrictedError
from django.shortcuts import get_object_or_404
from django.utils import timezone

from applications.services import locked_application, pending, require_paid
from examinations.services import TEST_ORDER, passes

from .models import License, LicenseClass


@transaction.atomic
def delete_unused_class(class_id):
    license_class = get_object_or_404(
        LicenseClass.objects.select_for_update(), pk=class_id
    )
    if license_class.applications.exists():
        raise ValidationError(
            "This license class is used by applications and cannot be deleted."
        )
    try:
        license_class.delete()
    except (IntegrityError, RestrictedError) as error:
        raise ValidationError(
            "This license class has related records and cannot be deleted."
        ) from error


def expiry_for(day, years):
    try:
        return day.replace(year=day.year + years)
    except (ValueError, OverflowError):
        if day.month == 2 and day.day == 29 and day.year + years <= 9999:
            return day.replace(year=day.year + years, day=28)
        raise ValidationError("Validity period exceeds the supported date range.")


@transaction.atomic
def issue_license(application_id):
    a = locked_application(application_id)
    pending(a)
    require_paid(a)
    if License.objects.filter(application=a).exists():
        raise ValidationError("A license has already been issued.")
    if not set(TEST_ORDER).issubset(passes(a)):
        raise ValidationError("Pass Vision, Theory and Practical before issuance.")
    today = timezone.localdate()
    lic = License.objects.create(
        application=a,
        issue_date=today,
        expiry_date=expiry_for(today, a.license_class.validity_years),
    )
    a.status = "Completed"
    a.save(update_fields=["status"])
    return lic


def issuance_details(a):
    tests = []
    lic = None
    ready = False
    expiry = None
    if a:
        for t in TEST_ORDER:
            result = (
                a.appointments.filter(test_type=t, result="Pass")
                .order_by("-recorded_at")
                .first()
            )
            last = (
                result
                or a.appointments.filter(test_type=t).order_by("-scheduled_at").first()
            )
            tests.append(
                {
                    "type": t,
                    "status": "Passed"
                    if result
                    else (
                        "Failed"
                        if last and last.result == "Fail"
                        else "Scheduled"
                        if last
                        else "Not scheduled"
                    ),
                    "date": last.scheduled_at if last else None,
                }
            )
        lic = License.objects.filter(application=a).first()
        ready = (
            a.status == "Pending"
            and a.is_paid
            and not lic
            and all(t["status"] == "Passed" for t in tests)
        )
        try:
            expiry = expiry_for(timezone.localdate(), a.license_class.validity_years)
        except ValidationError:
            ready = False
    return {"tests": tests, "license": lic, "ready": ready, "expiry": expiry}
