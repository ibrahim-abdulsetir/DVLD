import getpass
import os
from datetime import datetime, time, timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib.auth import password_validation
from django.contrib.auth.models import Group, User
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from accounts.roles import ADMIN, EXAMINER, OFFICER, ROLES
from applicants.models import Person
from applications.models import Application
from examinations.models import TestAppointment
from examinations.services import TEST_ORDER, slot_datetime
from licensing.models import License, LicenseClass
from licensing.services import issue_license
from payments.models import Payment

DEMO_USERS = (
    ("admin_demo", "Selin", "Kaya", ADMIN),
    ("officer_demo", "Emre", "Yilmaz", OFFICER),
    ("examiner_demo", "Leyla", "Aydin", EXAMINER),
)
LEGACY_PEOPLE = (
    ("00000000001", "Can Demir", (1991, 5, 14)),
    ("00000000002", "Elif Yildiz", (1992, 5, 14)),
    ("00000000003", "Nur Aksoy", (1993, 5, 14)),
    ("00000000004", "Ali Sahin", (1994, 5, 14)),
    ("00000000005", "Ece Kaya", (1995, 5, 14)),
)
ADDITIONAL_NAMES = (
    "Mert Aydin",
    "Zeynep Arslan",
    "Kerem Ozdemir",
    "Defne Celik",
    "Eren Yildirim",
    "Ada Koc",
    "Deniz Kurt",
    "Asli Gunes",
    "Bora Kaplan",
    "Mina Polat",
    "Arda Tas",
    "Duru Yalcin",
    "Canan Sahin",
    "Emir Cicek",
    "Selin Yavuz",
    "Umut Acar",
    "Ipek Dogan",
    "Baran Ozturk",
    "Eylul Aslan",
    "Kaan Tekin",
)
CLASS_DETAILS = (
    ("A", 20, 10, Decimal("750.00")),
    ("B", 18, 10, Decimal("1000.00")),
    ("C", 21, 5, Decimal("1500.00")),
    ("D", 24, 5, Decimal("2000.00")),
)
LEGACY_APPLICATIONS = (
    ("B", Decimal("1000.00")),
    ("A", Decimal("750.00")),
    ("C", Decimal("1500.00")),
    ("B", Decimal("1000.00")),
    ("D", Decimal("2000.00")),
)


def timestamp_at(day, hour=12):
    return timezone.make_aware(
        datetime.combine(day, time(hour=hour)),
        timezone.get_current_timezone(),
    )


class Command(BaseCommand):
    help = "Create repeatable fictional demo data for local development."

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("Demo seeding is available only with DJANGO_DEBUG=1.")

        users = self.ensure_demo_users()
        examiner = users["examiner_demo"]

        classes = {}
        for code, minimum_age, validity_years, _fee in CLASS_DETAILS:
            classes[code], _ = LicenseClass.objects.get_or_create(
                class_name=code,
                defaults={
                    "minimum_age": minimum_age,
                    "validity_years": validity_years,
                },
            )

        today = timezone.localdate()
        legacy_people = []
        for national_id, full_name, (year, month, day) in LEGACY_PEOPLE:
            person, _ = Person.objects.get_or_create(
                national_id=national_id,
                defaults={
                    "full_name": full_name,
                    "birth_date": datetime(year, month, day).date(),
                },
            )
            legacy_people.append(person)

        legacy_applications = []
        for index, (person, (class_code, fee)) in enumerate(
            zip(legacy_people, LEGACY_APPLICATIONS)
        ):
            application, _ = Application.objects.get_or_create(
                person=person,
                license_class=classes[class_code],
                required_fee=fee,
                defaults={
                    "application_date": today - timedelta(days=7 - index),
                    "status": "Cancelled" if index == 3 else "Pending",
                },
            )
            legacy_applications.append(application)

        self.ensure_legacy_payments(legacy_applications)
        self.ensure_legacy_appointments(legacy_applications, examiner, today)
        self.issue_if_ready(legacy_applications[2])

        applications = list(legacy_applications)
        additional_applications = self.create_additional_applications(
            classes, today
        )
        applications.extend(additional_applications)
        self.ensure_additional_payments(additional_applications)
        self.ensure_additional_appointments(
            additional_applications, examiner, today
        )
        for application in additional_applications[:14]:
            self.issue_if_ready(application)

        self.stdout.write(
            self.style.SUCCESS(
                "Demo data ready: "
                f"{Person.objects.filter(pk__in=[a.person_id for a in applications]).count()} "
                "fictional applicants, "
                f"{len(applications)} applications, "
                f"{Payment.objects.filter(application__in=applications).count()} payments, "
                f"{TestAppointment.objects.filter(application__in=applications).count()} "
                "test appointments, and "
                f"{License.objects.filter(application__in=applications).count()} licenses."
            )
        )
        self.stdout.write(
            "Sign in as admin_demo, officer_demo, or examiner_demo using the password "
            "chosen when the demo accounts were first created."
        )

    def ensure_demo_users(self):
        missing_users = [
            username
            for username, _first, _last, _role in DEMO_USERS
            if not User.objects.filter(username=username).exists()
        ]
        password = None
        if missing_users:
            password = os.getenv("DVLD_DEMO_PASSWORD") or getpass.getpass(
                "Choose a strong demo password for newly created demo users: "
            )
            try:
                password_validation.validate_password(password)
            except ValidationError as error:
                raise CommandError("; ".join(error.messages)) from error

        users = {}
        for username, first_name, last_name, role in DEMO_USERS:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={"first_name": first_name, "last_name": last_name},
            )
            if created:
                user.set_password(password)
                user.save(update_fields=["password"])

            current_roles = set(
                user.groups.filter(name__in=ROLES).values_list("name", flat=True)
            )
            if current_roles and current_roles != {role}:
                raise CommandError(
                    f"Demo account {username} already has a different role."
                )
            user.groups.add(Group.objects.get(name=role))
            users[username] = user
        return users

    def ensure_legacy_payments(self, applications):
        payments = {
            0: applications[0].required_fee,
            1: Decimal("200.00"),
            2: applications[2].required_fee,
            4: applications[4].required_fee,
        }
        for index, amount in payments.items():
            application = applications[index]
            if not application.payments.exists():
                Payment.objects.create(application=application, amount=amount)

    def ensure_legacy_appointments(self, applications, examiner, today):
        completed_application = applications[2]
        for index, test_type in enumerate(TEST_ORDER):
            scheduled_at = slot_datetime(
                today - timedelta(days=4 - index), "09:00"
            )
            TestAppointment.objects.get_or_create(
                application=completed_application,
                test_type=test_type,
                defaults={
                    "examiner": examiner,
                    "scheduled_at": scheduled_at,
                    "result": "Pass",
                    "recorded_at": scheduled_at + timedelta(minutes=20),
                },
            )

        ready_to_record = applications[0]
        TestAppointment.objects.get_or_create(
            application=ready_to_record,
            test_type="Vision",
            defaults={
                "examiner": examiner,
                "scheduled_at": timezone.now() - timedelta(minutes=30),
            },
        )

        future_application = applications[4]
        TestAppointment.objects.get_or_create(
            application=future_application,
            test_type="Vision",
            defaults={
                "examiner": examiner,
                "scheduled_at": slot_datetime(today + timedelta(days=1), "10:00"),
            },
        )

    def create_additional_applications(self, classes, today):
        applications = []
        for index, full_name in enumerate(ADDITIONAL_NAMES):
            national_id = f"9900000{index + 1:04d}"
            person, _ = Person.objects.get_or_create(
                national_id=national_id,
                defaults={
                    "full_name": full_name,
                    "birth_date": datetime(
                        1980 + index % 20, index % 12 + 1, 14
                    ).date(),
                },
            )
            class_code, _minimum_age, _validity_years, fee = CLASS_DETAILS[
                index % len(CLASS_DETAILS)
            ]
            application, _ = Application.objects.get_or_create(
                person=person,
                license_class=classes[class_code],
                required_fee=fee,
                defaults={
                    "application_date": today - timedelta(days=60 + index * 3)
                },
            )
            applications.append(application)
        return applications

    def ensure_additional_payments(self, applications):
        for application in applications[:18]:
            installment = application.required_fee / 2
            for part in (1, 2):
                payment_date = application.application_date + timedelta(days=part)
                Payment.objects.get_or_create(
                    application=application,
                    amount=installment,
                    payment_date=timestamp_at(payment_date),
                )

    def ensure_additional_appointments(self, applications, examiner, today):
        for application in applications[:14]:
            for test_index, test_type in enumerate(TEST_ORDER):
                test_day = application.application_date + timedelta(
                    days=5 + test_index
                )
                scheduled_at = slot_datetime(test_day, "09:00")
                TestAppointment.objects.get_or_create(
                    application=application,
                    test_type=test_type,
                    defaults={
                        "examiner": examiner,
                        "scheduled_at": scheduled_at,
                        "result": "Pass",
                        "recorded_at": scheduled_at + timedelta(minutes=20),
                    },
                )

        future_application = applications[14]
        failed_at = slot_datetime(today - timedelta(days=1), "09:00")
        TestAppointment.objects.get_or_create(
            application=future_application,
            test_type="Vision",
            result="Fail",
            defaults={
                "examiner": examiner,
                "scheduled_at": failed_at,
                "recorded_at": failed_at + timedelta(minutes=20),
            },
        )
        TestAppointment.objects.get_or_create(
            application=future_application,
            test_type="Vision",
            result__isnull=True,
            defaults={
                "examiner": examiner,
                "scheduled_at": slot_datetime(today + timedelta(days=2), "10:00"),
            },
        )

    def issue_if_ready(self, application):
        if (
            application.status == "Pending"
            and not License.objects.filter(application=application).exists()
        ):
            issue_license(application.pk)
