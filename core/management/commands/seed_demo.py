import getpass
import os
from datetime import date, timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib.auth import password_validation
from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from accounts.roles import ADMIN, EXAMINER, OFFICER
from applicants.models import Person
from applications.models import Application
from examinations.models import TestAppointment
from examinations.services import slot_datetime
from licensing.models import LicenseClass
from licensing.services import issue_license
from payments.models import Payment


class Command(BaseCommand):
    help = "Create fictional demonstration data and staff accounts in an empty development database."

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("Demo seeding is available only with DJANGO_DEBUG=1.")
        if Application.objects.exists() or Person.objects.exists():
            raise CommandError(
                "Demo data already exists or the database is in use. No changes were made."
            )
        users = [
            ("admin_demo", "Selin", "Kaya", ADMIN),
            ("officer_demo", "Emre", "Yilmaz", OFFICER),
            ("examiner_demo", "Leyla", "Aydin", EXAMINER),
        ]
        if User.objects.filter(username__in=[u[0] for u in users]).exists():
            raise CommandError("Demo usernames already exist. No changes were made.")
        pwd = os.getenv("DVLD_DEMO_PASSWORD") or getpass.getpass(
            "Choose a strong demo password for the three demo users: "
        )
        try:
            password_validation.validate_password(pwd)
        except Exception as e:
            raise CommandError(str(e))
        for username, first, last, role in users:
            user = User.objects.create_user(
                username=username, first_name=first, last_name=last, password=pwd
            )
            user.groups.add(Group.objects.get(name=role))
        examiner = User.objects.get(username="examiner_demo")
        klass = {}
        for code, age, years in [
            ("A", 20, 10),
            ("B", 18, 10),
            ("C", 21, 5),
            ("D", 24, 5),
        ]:
            klass[code], _ = LicenseClass.objects.get_or_create(
                class_name=code, defaults={"minimum_age": age, "validity_years": years}
            )
        today = timezone.localdate()
        people = []
        for i, name in enumerate(
            ["Can Demir", "Elif Yildiz", "Nur Aksoy", "Ali Sahin", "Ece Kaya"], 1
        ):
            people.append(
                Person.objects.create(
                    national_id=f"0000000{i:04d}",
                    full_name=name,
                    birth_date=date(1990 + i, 5, 14),
                )
            )
        apps = []
        for i, (p, code, fee) in enumerate(
            zip(people, ["B", "A", "C", "B", "D"], [1000, 750, 1500, 1000, 2000])
        ):
            apps.append(
                Application.objects.create(
                    person=p,
                    license_class=klass[code],
                    application_date=today - timedelta(days=7 - i),
                    required_fee=Decimal(fee),
                )
            )
        now = timezone.now()
        for a in [apps[0], apps[2], apps[4]]:
            Payment.objects.create(
                application=a,
                amount=a.required_fee,
                payment_date=now - timedelta(days=2),
            )
        Payment.objects.create(application=apps[1], amount=Decimal(200))
        apps[3].status = "Cancelled"
        apps[3].save(update_fields=["status"])
        for i, t in enumerate(["Vision", "Theory", "Practical"]):
            when = now - timedelta(days=4 - i)
            TestAppointment.objects.create(
                application=apps[2],
                examiner=examiner,
                test_type=t,
                scheduled_at=when,
                result="Pass",
                recorded_at=when + timedelta(minutes=20),
            )
        issue_license(apps[2].pk)
        # One available-to-record test for the demo and one future appointment.
        when = now - timedelta(minutes=30)
        TestAppointment.objects.create(
            application=apps[0],
            examiner=examiner,
            test_type="Vision",
            scheduled_at=when,
        )
        future = slot_datetime(today + timedelta(days=1), "10:00")
        TestAppointment.objects.create(
            application=apps[4],
            examiner=examiner,
            test_type="Vision",
            scheduled_at=future,
        )
        self.stdout.write(
            self.style.SUCCESS(
                "Demo ready: admin_demo, officer_demo, examiner_demo. Sign in using the password you chose."
            )
        )
