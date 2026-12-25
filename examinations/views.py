from datetime import date, timedelta

from django.contrib import messages
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_GET, require_http_methods

from accounts.roles import EXAMINER, OFFICER, role_required
from applications.selectors import chosen_application
from core.utils import page, parse_day, record_id

from . import services
from .forms import ResultForm, ScheduleForm
from .models import TESTS, TestAppointment


@role_required(OFFICER)
@require_http_methods(["GET", "POST"])
def schedule(request):
    # GET checks the selected examiner and date; POST commits only after rechecking.
    a = chosen_application(
        request.POST.get("application")
        if request.method == "POST"
        else request.GET.get("application")
    )
    day = parse_day(request.GET.get("day"), timezone.localdate())
    initial = {
        "application": a.pk if a else None,
        "day": day,
        "test_type": request.GET.get("test_type", "Vision"),
        "examiner": request.GET.get("examiner"),
    }
    form = ScheduleForm(
        request.POST if request.method == "POST" else None, initial=initial
    )
    slots = []
    if request.method == "POST":
        if a and a.status != "Pending":
            form.add_error(None, "Only pending applications can be changed.")
        if form.is_valid():
            data = form.cleaned_data
            try:
                ap = services.book_test(
                    data["application"].pk,
                    data["examiner"].pk,
                    data["test_type"],
                    data["day"],
                    data["slot"],
                )
            except ValidationError as e:
                form.add_error(None, e)
            else:
                messages.success(request, f"Appointment #{ap.pk} booked.")
                return redirect(
                    reverse("applications") + f"?selected={ap.application_id}"
                )
            slots = services.available_slots(data["examiner"].pk, data["day"])
    else:
        e = request.GET.get("examiner", "")
        if (
            record_id(e) is not None
            and User.objects.filter(
                pk=record_id(e), is_active=True, groups__name=EXAMINER
            ).exists()
        ):
            slots = services.available_slots(record_id(e), day)
    examiner_value = (
        request.POST.get("examiner")
        if request.method == "POST"
        else request.GET.get("examiner")
    )
    selected_examiner = (
        User.objects.filter(
            pk=record_id(examiner_value), is_active=True, groups__name=EXAMINER
        ).first()
        if record_id(examiner_value) is not None
        else None
    )
    return render(
        request,
        "examinations/schedule.html",
        {
            "title": "Test Scheduling",
            "form": form,
            "selected": a,
            "slots": slots,
            "selected_examiner": selected_examiner,
            "checked": request.method == "POST" or bool(request.GET.get("examiner")),
        },
    )


def examiner_schedule(request, results=False):
    day = parse_day(request.GET.get("day"))
    qs = TestAppointment.objects.filter(
        examiner=request.user, scheduled_at__date=day
    ).select_related("application__person", "application__license_class", "examiner")
    t = request.GET.get("test_type")
    if t in dict(TESTS):
        qs = qs.filter(test_type=t)
    status = request.GET.get("status")
    if status == "Completed":
        qs = qs.filter(result__isnull=False)
    elif status == "Scheduled":
        qs = qs.filter(result__isnull=True)
    p = page(request, qs)
    raw = request.GET.get("selected", "")
    selected = (
        get_object_or_404(qs, pk=record_id(raw))
        if record_id(raw) is not None
        else next(iter(p.object_list), None)
    )
    return render(
        request,
        "examinations/appointments.html",
        {
            "title": "Test Results" if results else "Assigned Appointments",
            "page": p,
            "selected": selected,
            "day": day,
            "previous": day - timedelta(days=1) if day > date.min else day,
            "next_day": day + timedelta(days=1) if day < date.max else day,
            "types": dict(TESTS),
            "total": qs.count(),
            "completed": qs.filter(result__isnull=False).count(),
            "scheduled": qs.filter(result__isnull=True).count(),
        },
    )


@role_required(EXAMINER)
@require_GET
def appointments(request):
    return examiner_schedule(request)


@role_required(EXAMINER)
@require_GET
def results(request):
    return examiner_schedule(request, True)


@role_required(EXAMINER)
@require_http_methods(["GET", "POST"])
def result_form(request, pk):
    ap = get_object_or_404(
        TestAppointment.objects.select_related(
            "application__person", "application__license_class", "examiner"
        ),
        pk=pk,
        examiner=request.user,
    )
    form = ResultForm(request.POST if request.method == "POST" else None)
    can_record = (
        ap.result is None
        and ap.scheduled_at <= timezone.now()
        and ap.application.status == "Pending"
    )
    if request.method == "POST" and form.is_valid():
        try:
            services.record_result(ap.pk, request.user.pk, form.cleaned_data["result"])
        except ValidationError as e:
            form.add_error(None, e)
            ap.refresh_from_db()
            can_record = (
                ap.result is None
                and ap.scheduled_at <= timezone.now()
                and ap.application.status == "Pending"
            )
        else:
            messages.success(request, "Test result saved.")
            return redirect(
                reverse("appointments")
                + "?day="
                + timezone.localtime(ap.scheduled_at).date().isoformat()
                + f"&selected={ap.pk}"
            )
    return render(
        request,
        "examinations/result_form.html",
        {
            "title": "Record Test Results",
            "appointment": ap,
            "form": form,
            "can_record": can_record,
        },
    )
