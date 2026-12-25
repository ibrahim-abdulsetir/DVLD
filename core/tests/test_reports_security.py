from datetime import date

from django.contrib.auth.models import Group, User
from django.db import IntegrityError, connection, transaction
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from applicants.models import Person
from applications.models import Application
from examinations.models import TestAppointment
from licensing.models import License, LicenseClass
from payments.models import Payment
from reports.selectors import report_rows


class ReportsSecurityTests(TestCase):
    def setUp(self):
        for role, name in [
            ("Administrator", "admin"),
            ("Licensing Officer", "officer"),
            ("Examiner", "exam"),
        ]:
            u = User.objects.create_user(username=name, password="test")
            u.groups.add(Group.objects.get(name=role))
            setattr(self, name, u)
        self.p = Person.objects.create(
            national_id="01234567890",
            full_name="Example Student",
            birth_date=date(2000, 1, 1),
        )
        self.b = LicenseClass.objects.create(
            class_name="B", minimum_age=18, validity_years=10
        )
        self.c = LicenseClass.objects.create(
            class_name="C", minimum_age=21, validity_years=5
        )
        self.a = Application.objects.create(
            person=self.p,
            license_class=self.b,
            application_date=date(2026, 12, 1),
            required_fee=100,
        )
        self.client.force_login(self.admin)

    def test_report_inclusive_dates_and_zero_classes(self):
        Application.objects.create(
            person=self.p,
            license_class=self.b,
            application_date=date(2026, 12, 31),
            required_fee=100,
            status="Cancelled",
        )
        Application.objects.create(
            person=self.p,
            license_class=self.b,
            application_date=date(2027, 1, 1),
            required_fee=100,
        )
        rows, totals = report_rows(date(2026, 12, 1), date(2026, 12, 31))
        self.assertEqual(
            totals, {"pending": 1, "completed": 0, "cancelled": 1, "total": 2}
        )
        self.assertEqual(rows[1]["total"], 0)
        q = {"report_type": "class_summary", "start": "2026-12-01", "end": "2026-12-31"}
        self.assertContains(self.client.get(reverse("reports"), q), "Truck")
        q["export"] = "pdf"
        r = self.client.get(reverse("reports"), q)
        self.assertEqual(r["Content-Type"], "application/pdf")
        self.assertTrue(r.content.startswith(b"%PDF"))
        q["end"] = "2026-11-30"
        self.assertEqual(self.client.get(reverse("reports"), q).status_code, 400)

    def test_dashboard(self):
        self.assertContains(self.client.get(reverse("dashboard")), "Employees by role")
        r = self.client.get(reverse("dashboard"))
        self.assertIn(("Pending applications", 1), r.context["metrics"])

    def test_every_screen_and_role_boundaries(self):
        role_urls = {
            "admin": ["dashboard", "employees", "classes", "reports"],
            "officer": ["people", "applications", "payments", "schedule", "issuance"],
            "exam": ["appointments", "results"],
        }
        for actor, allowed in role_urls.items():
            self.client.force_login(getattr(self, actor))
            for urls in role_urls.values():
                for url in urls:
                    self.assertEqual(
                        self.client.get(reverse(url)).status_code,
                        200 if url in allowed else 403,
                        (actor, url),
                    )
        ap = TestAppointment.objects.create(
            application=self.a,
            examiner=self.exam,
            test_type="Vision",
            scheduled_at=timezone.now(),
        )
        self.assertEqual(
            self.client.get(reverse("result_form", args=[ap.pk])).status_code, 200
        )
        self.client.force_login(self.officer)
        self.assertEqual(
            self.client.get(reverse("result_form", args=[ap.pk])).status_code, 403
        )

    def test_post_and_csrf(self):
        self.client.force_login(self.officer)
        self.assertEqual(
            self.client.get(
                reverse("application_cancel", args=[self.a.pk])
            ).status_code,
            405,
        )
        c = Client(enforce_csrf_checks=True)
        c.force_login(self.officer)
        self.assertEqual(
            c.post(reverse("application_cancel", args=[self.a.pk])).status_code, 403
        )
        self.a.refresh_from_db()
        self.assertEqual(self.a.status, "Pending")

    def test_database_checks_and_restrict(self):
        for op in [
            lambda: Payment.objects.create(application=self.a, amount=0),
            lambda: License.objects.create(
                application=self.a,
                issue_date=date(2026, 1, 1),
                expiry_date=date(2026, 1, 1),
            ),
            lambda: TestAppointment.objects.create(
                application=self.a,
                examiner=self.exam,
                test_type="Vision",
                scheduled_at=timezone.now(),
                result="Pass",
            ),
            lambda: TestAppointment.objects.create(
                application=self.a,
                examiner_id=2147483647,
                test_type="Vision",
                scheduled_at=timezone.now(),
            ),
        ]:
            with self.assertRaises(IntegrityError):
                with transaction.atomic():
                    op()
        with self.assertRaises(IntegrityError):
            with transaction.atomic(), connection.cursor() as c:
                c.execute("DELETE FROM people WHERE person_id=%s", [self.p.pk])

    def test_inactive_login(self):
        self.client.logout()
        self.admin.is_active = False
        self.admin.save()
        r = self.client.post(
            reverse("login"), {"username": "admin", "password": "test"}
        )
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 302)
