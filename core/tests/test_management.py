from datetime import date
from unittest.mock import patch

from django.contrib.auth.models import Group, User
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from applicants.models import Person
from applications.models import Application
from examinations.models import TestAppointment
from licensing.models import License, LicenseClass
from payments.models import Payment


class ManagementTests(TestCase):
    def setUp(self):
        for role, username in [
            ("Administrator", "admin"),
            ("Licensing Officer", "officer"),
            ("Examiner", "exam"),
        ]:
            u = User.objects.create_user(username=username, password="test")
            u.groups.add(Group.objects.get(name=role))
            setattr(self, username, u)
        self.k = LicenseClass.objects.create(
            class_name="B", minimum_age=18, validity_years=10
        )

    def test_employee_create_edit_deactivate_and_self_protection(self):
        self.client.force_login(self.admin)
        data = {
            "username": "new",
            "first_name": "New",
            "last_name": "Person",
            "role": "Examiner",
            "is_active": "on",
            "password": "Difficult-test-810!",
        }
        r = self.client.post(reverse("employee_add"), data)
        self.assertEqual(r.status_code, 302)
        u = User.objects.get(username="new")
        self.assertTrue(u.check_password(data["password"]))
        self.assertTrue(u.groups.filter(name="Examiner").exists())
        data.update(role="Licensing Officer")
        self.assertEqual(
            self.client.post(reverse("employee_edit", args=[u.pk]), data).status_code,
            302,
        )
        self.assertEqual(
            list(u.groups.values_list("name", flat=True)), ["Licensing Officer"]
        )
        self.client.post(reverse("employee_toggle", args=[u.pk]), {"active": "0"})
        u.refresh_from_db()
        self.assertFalse(u.is_active)
        self.assertEqual(
            self.client.post(
                reverse("employee_toggle", args=[self.admin.pk]), {"active": "0"}
            ).status_code,
            403,
        )
        self.assertContains(self.client.get(reverse("employees")), "Your account")

    def test_classes(self):
        self.client.force_login(self.admin)
        self.assertEqual(
            self.client.post(
                reverse("class_add"),
                {"class_name": "C", "minimum_age": 21, "validity_years": 5},
            ).status_code,
            302,
        )
        self.assertContains(self.client.get(reverse("classes") + "?q=truck"), "Truck")
        self.assertEqual(
            self.client.post(
                reverse("class_edit", args=[self.k.pk]),
                {"class_name": "B", "minimum_age": 19, "validity_years": 10},
            ).status_code,
            302,
        )
        self.k.refresh_from_db()
        self.assertEqual(self.k.minimum_age, 19)

    def test_class_delete_only_when_unused(self):
        self.client.force_login(self.admin)
        unused = LicenseClass.objects.create(
            class_name="C", minimum_age=21, validity_years=5
        )
        self.assertEqual(
            self.client.post(reverse("class_delete", args=[unused.pk])).status_code,
            302,
        )
        self.assertFalse(LicenseClass.objects.filter(pk=unused.pk).exists())

        person = Person.objects.create(
            national_id="01234567890",
            full_name="Class Applicant",
            birth_date=date(2000, 1, 1),
        )
        Application.objects.create(
            person=person, license_class=self.k, required_fee=100
        )
        response = self.client.post(
            reverse("class_delete", args=[self.k.pk]), follow=True
        )
        self.assertContains(response, "used by applications")
        self.assertTrue(LicenseClass.objects.filter(pk=self.k.pk).exists())

    def test_applicant_application_workflow(self):
        self.client.force_login(self.officer)
        d = {
            "national_id": "01234567890",
            "full_name": "Ada Tester",
            "birth_date": "2000-01-01",
        }
        self.assertEqual(self.client.post(reverse("person_add"), d).status_code, 302)
        p = Person.objects.get(national_id=d["national_id"])
        r = self.client.get(reverse("people"))
        self.assertContains(r, "7890")
        self.assertNotContains(r, d["national_id"])
        d["full_name"] = "Ada Updated"
        self.client.post(reverse("person_edit", args=[p.pk]), d)
        r = self.client.post(
            reverse("application_add"),
            {
                "person": p.pk,
                "license_class": self.k.pk,
                "application_date": "2026-12-01",
                "required_fee": "100",
            },
        )
        self.assertEqual(r.status_code, 302)
        a = Application.objects.get()
        self.assertEqual(a.status, "Pending")
        self.assertContains(self.client.get(reverse("applications")), "Ada Updated")
        self.client.post(reverse("application_cancel", args=[a.pk]))
        a.refresh_from_db()
        self.assertEqual(a.status, "Cancelled")

    def test_applicant_delete_only_when_unreferenced(self):
        self.client.force_login(self.officer)
        unused = Person.objects.create(
            national_id="01234567890",
            full_name="Unreferenced Applicant",
            birth_date=date(2000, 1, 1),
        )
        self.assertEqual(
            self.client.post(reverse("person_delete", args=[unused.pk])).status_code,
            302,
        )
        self.assertFalse(Person.objects.filter(pk=unused.pk).exists())
        self.assertEqual(
            self.client.get(reverse("person_delete", args=[unused.pk])).status_code,
            405,
        )

        referenced = Person.objects.create(
            national_id="01234567891",
            full_name="Referenced Applicant",
            birth_date=date(2000, 1, 1),
        )
        Application.objects.create(
            person=referenced, license_class=self.k, required_fee=100
        )
        response = self.client.post(
            reverse("person_delete", args=[referenced.pk]), follow=True
        )
        self.assertContains(response, "has applications")
        self.assertTrue(Person.objects.filter(pk=referenced.pk).exists())

    def test_application_delete_only_for_empty_pending_drafts(self):
        self.client.force_login(self.officer)
        person = Person.objects.create(
            national_id="01234567890",
            full_name="Draft Applicant",
            birth_date=date(2000, 1, 1),
        )
        empty_draft = Application.objects.create(
            person=person, license_class=self.k, required_fee=100
        )
        edit_data = {
            "person": person.pk,
            "license_class": self.k.pk,
            "application_date": timezone.localdate().isoformat(),
            "required_fee": "125.00",
        }
        self.assertEqual(
            self.client.post(
                reverse("application_edit", args=[empty_draft.pk]), edit_data
            ).status_code,
            302,
        )
        empty_draft.refresh_from_db()
        self.assertEqual(str(empty_draft.required_fee), "125.00")
        self.assertEqual(
            self.client.post(
                reverse("application_delete", args=[empty_draft.pk])
            ).status_code,
            302,
        )
        self.assertFalse(Application.objects.filter(pk=empty_draft.pk).exists())

        payment_draft = Application.objects.create(
            person=person, license_class=self.k, required_fee=100
        )
        Payment.objects.create(application=payment_draft, amount=10)
        response = self.client.post(
            reverse("application_delete", args=[payment_draft.pk]), follow=True
        )
        self.assertContains(response, "payment, test, or license history")
        self.assertTrue(Application.objects.filter(pk=payment_draft.pk).exists())
        edit_data["required_fee"] = "150.00"
        response = self.client.post(
            reverse("application_edit", args=[payment_draft.pk]), edit_data
        )
        self.assertContains(response, "payment, test, or license history")
        payment_draft.refresh_from_db()
        self.assertEqual(str(payment_draft.required_fee), "100.00")

        cancelled_draft = Application.objects.create(
            person=person,
            license_class=self.k,
            required_fee=100,
            status="Cancelled",
        )
        response = self.client.post(
            reverse("application_delete", args=[cancelled_draft.pk]), follow=True
        )
        self.assertContains(response, "Only pending applications")
        self.assertTrue(Application.objects.filter(pk=cancelled_draft.pk).exists())

    def test_employee_delete_requires_inactive_and_keeps_test_history(self):
        self.client.force_login(self.admin)
        active = User.objects.create_user(username="active_delete", password="test")
        active.groups.add(Group.objects.get(name="Examiner"))
        response = self.client.post(
            reverse("employee_delete", args=[active.pk]), follow=True
        )
        self.assertContains(response, "Deactivate the employee")
        self.assertTrue(User.objects.filter(pk=active.pk).exists())

        assigned = User.objects.create_user(
            username="assigned_delete", password="test", is_active=False
        )
        assigned.groups.add(Group.objects.get(name="Examiner"))
        person = Person.objects.create(
            national_id="01234567890",
            full_name="Assigned Test Applicant",
            birth_date=date(2000, 1, 1),
        )
        application = Application.objects.create(
            person=person, license_class=self.k, required_fee=100
        )
        TestAppointment.objects.create(
            application=application,
            examiner=assigned,
            test_type="Vision",
            scheduled_at=timezone.now(),
        )
        response = self.client.post(
            reverse("employee_delete", args=[assigned.pk]), follow=True
        )
        self.assertContains(response, "assigned test history")
        self.assertTrue(User.objects.filter(pk=assigned.pk).exists())

        removable = User.objects.create_user(
            username="removable", password="test", is_active=False
        )
        removable.groups.add(Group.objects.get(name="Examiner"))
        self.assertEqual(
            self.client.post(reverse("employee_delete", args=[removable.pk])).status_code,
            302,
        )
        self.assertFalse(User.objects.filter(pk=removable.pk).exists())
        self.assertFalse(
            removable.groups.through.objects.filter(user_id=removable.pk).exists()
        )

    def test_roles_and_underage_form(self):
        self.client.force_login(self.exam)
        self.assertEqual(self.client.get(reverse("people")).status_code, 403)
        self.assertEqual(self.client.get(reverse("employees")).status_code, 403)
        self.client.force_login(self.officer)
        self.assertEqual(self.client.get(reverse("classes")).status_code, 403)
        p = Person.objects.create(
            national_id="99999999999", full_name="Young", birth_date=date(2020, 1, 1)
        )
        r = self.client.post(
            reverse("application_add"),
            {
                "person": p.pk,
                "license_class": self.k.pk,
                "application_date": "2026-01-01",
                "required_fee": "50",
            },
        )
        self.assertContains(r, "minimum age")
        self.assertFalse(Application.objects.exists())

    @override_settings(DEBUG=True)
    @patch(
        "core.management.commands.seed_demo.getpass.getpass",
        return_value="Difficult-demo-482!",
    )
    def test_demo_seed_is_repeatable_and_meets_sprint_volumes(self, password_prompt):
        call_command("seed_demo", verbosity=0)
        first_counts = (
            Person.objects.count(),
            Application.objects.count(),
            Application.objects.filter(status="Completed").count(),
            Application.objects.filter(status="Cancelled").count(),
            Application.objects.filter(status="Pending").count(),
            Payment.objects.count(),
            TestAppointment.objects.count(),
            License.objects.count(),
        )
        call_command("seed_demo", verbosity=0)

        self.assertEqual(password_prompt.call_count, 1)
        self.assertEqual(
            (
                Person.objects.count(),
                Application.objects.count(),
                Application.objects.filter(status="Completed").count(),
                Application.objects.filter(status="Cancelled").count(),
                Application.objects.filter(status="Pending").count(),
                Payment.objects.count(),
                TestAppointment.objects.count(),
                License.objects.count(),
            ),
            first_counts,
        )
        self.assertEqual(Person.objects.count(), 25)
        self.assertEqual(Application.objects.count(), 25)
        self.assertEqual(Payment.objects.count(), 40)
        self.assertEqual(TestAppointment.objects.count(), 49)
        self.assertEqual(License.objects.count(), 15)
