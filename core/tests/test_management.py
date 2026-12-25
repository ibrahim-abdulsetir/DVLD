from datetime import date

from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.urls import reverse

from applicants.models import Person
from applications.models import Application
from licensing.models import LicenseClass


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
