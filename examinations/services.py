"""Booking and recording rules; writes lock their parent application."""

from datetime import datetime

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone

from accounts.roles import EXAMINER
from applications.services import locked_application, pending, require_paid

from .models import TESTS, TestAppointment

SLOTS = ("09:00", "10:00", "11:00", "14:00", "15:00")
TEST_ORDER = tuple(t for t, _ in TESTS)


def available_slots(examiner_id, day):
    used = set(
        TestAppointment.objects.filter(
            examiner_id=examiner_id, scheduled_at__date=day
        ).values_list("scheduled_at", flat=True)
    )
    return [
        s
        for s in SLOTS
        if slot_datetime(day, s) not in used and slot_datetime(day, s) > timezone.now()
    ]


def slot_datetime(day, slot):
    return timezone.make_aware(
        datetime.combine(day, datetime.strptime(slot, "%H:%M").time()),
        timezone.get_current_timezone(),
    )


def passes(a):
    return set(a.appointments.filter(result="Pass").values_list("test_type", flat=True))


@transaction.atomic
def book_test(application_id, examiner_id, test_type, day, slot):
    a = locked_application(application_id)
    pending(a)
    require_paid(a)
    examiner = User.objects.filter(
        pk=examiner_id, is_active=True, groups__name=EXAMINER
    ).first()
    if not examiner:
        raise ValidationError("Select an active examiner.")
    if test_type not in TEST_ORDER or slot not in SLOTS:
        raise ValidationError("Invalid test type or time.")
    done = passes(a)
    next_type = next((t for t in TEST_ORDER if t not in done), None)
    if next_type is None:
        raise ValidationError("All tests have already been passed.")
    if test_type != next_type:
        raise ValidationError(f"The next required test is {next_type}.")
    if a.appointments.filter(result__isnull=True).exists():
        raise ValidationError("This application already has an unrecorded test.")
    scheduled = slot_datetime(day, slot)
    if scheduled <= timezone.now():
        raise ValidationError("Choose a future appointment.")
    if TestAppointment.objects.filter(
        examiner=examiner, scheduled_at=scheduled
    ).exists():
        raise ValidationError(
            "That examiner's time is already booked. Choose another slot."
        )
    try:
        with transaction.atomic():
            return TestAppointment.objects.create(
                application=a,
                examiner=examiner,
                test_type=test_type,
                scheduled_at=scheduled,
            )
    except IntegrityError:
        raise ValidationError("This slot is no longer available. Choose another time.")


@transaction.atomic
def record_result(appointment_id, examiner_id, result):
    ap = get_object_or_404(TestAppointment, pk=appointment_id, examiner_id=examiner_id)
    a = locked_application(ap.application_id)
    pending(a)
    if result not in ("Pass", "Fail"):
        raise ValidationError("Select Pass or Fail.")
    now = timezone.now()
    updated = TestAppointment.objects.filter(
        pk=appointment_id,
        examiner_id=examiner_id,
        result__isnull=True,
        scheduled_at__lte=now,
    ).update(result=result, recorded_at=now)
    if updated != 1:
        raise ValidationError(
            "Result was not saved. The appointment is already recorded or has not started."
        )
