from datetime import date

from django.contrib.auth.models import Group, User
from django.db import IntegrityError, ProgrammingError, connection, transaction
from django.test import TestCase
from django.urls import reverse

from applicants.models import Person
from applications.models import Application
from licensing.models import LicenseClass


class FoundationTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username="admin", password="NotSimple-940!"
        )
        self.admin.groups.add(Group.objects.get(name="Administrator"))
        self.person = Person.objects.create(
            national_id="01234567890",
            full_name="Applicant",
            birth_date=date(2000, 1, 1),
        )
        self.cls = LicenseClass.objects.create(
            class_name="B", minimum_age=18, validity_years=10
        )

    def test_role_groups(self):
        self.assertEqual(
            set(Group.objects.values_list("name", flat=True)),
            {"Administrator", "Licensing Officer", "Examiner"},
        )

    def test_login_logout_and_roles(self):
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 302)
        r = self.client.post(
            reverse("login"), {"username": "admin", "password": "NotSimple-940!"}
        )
        self.assertRedirects(r, reverse("home"), fetch_redirect_response=False)
        self.assertEqual(self.client.get(reverse("home")).url, reverse("dashboard"))
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 200)
        self.assertEqual(self.client.post(reverse("logout")).status_code, 302)
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 302)

    def test_underage_trigger(self):
        with self.assertRaises(ProgrammingError):
            with transaction.atomic():
                Application.objects.create(
                    person=self.person,
                    license_class=self.cls,
                    application_date=date(2017, 12, 31),
                    required_fee=50,
                )
        self.assertTrue(
            Application.objects.create(
                person=self.person,
                license_class=self.cls,
                application_date=date(2018, 1, 1),
                required_fee=50,
            ).pk
        )

    def test_database_constraints(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Person.objects.create(
                    national_id="wrong", full_name="N", birth_date=date(2000, 1, 1)
                )
        with connection.cursor() as c:
            c.execute(
                "SELECT count(*) FROM information_schema.columns WHERE table_schema='public' AND table_name IN ('people','license_classes','applications','test_appointments','licenses','payments')"
            )
            self.assertEqual(c.fetchone()[0], 29)
            c.execute(
                "SELECT count(*) FROM information_schema.columns WHERE table_schema='public' AND identity_generation='ALWAYS' AND table_name IN ('people','license_classes','applications','test_appointments','licenses','payments')"
            )
            self.assertEqual(c.fetchone()[0], 6)

    def test_trigger_on_application_update(self):
        a = Application.objects.create(
            person=self.person,
            license_class=self.cls,
            application_date=date(2018, 1, 1),
            required_fee=50,
        )
        with self.assertRaises(ProgrammingError):
            with transaction.atomic():
                Application.objects.filter(pk=a.pk).update(
                    application_date=date(2017, 1, 1)
                )
        a.refresh_from_db()
        self.assertEqual(a.application_date, date(2018, 1, 1))
