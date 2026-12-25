from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth.models import Group, User
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from applicants.models import Person
from applications.models import Application
from examinations import services
from examinations.models import TestAppointment
from licensing.models import License, LicenseClass
from licensing.services import expiry_for


class WorkflowTests(TestCase):
    def setUp(self):
        for role, username in [
            ("Licensing Officer", "officer"),
            ("Examiner", "exam"),
            ("Examiner", "other"),
        ]:
            u = User.objects.create_user(username=username, password="test")
            u.groups.add(Group.objects.get(name=role))
            setattr(self, username, u)
        self.p = Person.objects.create(
            national_id="01234567890",
            full_name="Can Demir",
            birth_date=date(2000, 1, 1),
        )
        self.k = LicenseClass.objects.create(
            class_name="B", minimum_age=18, validity_years=10
        )
        self.a = Application.objects.create(
            person=self.p, license_class=self.k, required_fee=100
        )
        self.day = timezone.localdate() + timedelta(days=1)
        self.client.force_login(self.officer)

    def post_payment(self, amount):
        return self.client.post(
            reverse("payments"), {"application": self.a.pk, "amount": amount}
        )

    def test_payment_partial_receipt_and_overpayment(self):
        self.assertEqual(self.post_payment(40).status_code, 302)
        self.assertEqual(self.a.paid_amount, Decimal("40"))
        self.assertContains(self.post_payment(70), "outstanding fee")
        self.assertEqual(self.post_payment(60).status_code, 302)
        self.assertTrue(self.a.is_paid)
        self.assertContains(
            self.client.get(reverse("payments") + "?status=Paid"), "Can Demir"
        )
        self.assertNotContains(
            self.client.get(reverse("payments") + "?status=Unpaid"), "Can Demir"
        )
        p = self.a.payments.first()
        self.assertContains(
            self.client.get(reverse("receipt", args=[p.pk])), f"Receipt #{p.pk}"
        )

    def book(self, test_type="Vision", slot="09:00"):
        return self.client.post(
            reverse("schedule"),
            {
                "application": self.a.pk,
                "examiner": self.exam.pk,
                "test_type": test_type,
                "day": self.day.isoformat(),
                "slot": slot,
            },
        )

    def test_booking_with_fee_sequence_and_available_slots(self):
        self.assertContains(self.book(), "fee must be paid")
        self.post_payment(100)
        self.assertContains(self.book("Theory"), "next required test is Vision")
        self.assertContains(
            self.client.get(
                reverse("schedule"),
                {
                    "application": self.a.pk,
                    "examiner": self.exam.pk,
                    "day": self.day.isoformat(),
                    "test_type": "Vision",
                },
            ),
            "09:00",
        )
        self.assertEqual(self.book().status_code, 302)
        ap = self.a.appointments.get()
        self.assertIsNone(ap.result)
        self.assertIsNone(ap.recorded_at)
        self.assertNotIn("09:00", services.available_slots(self.exam.pk, self.day))
        self.assertContains(self.book(slot="10:00"), "unrecorded test")
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                TestAppointment.objects.create(
                    application=self.a,
                    examiner=self.exam,
                    test_type="Vision",
                    scheduled_at=ap.scheduled_at,
                )

    def test_examiner_ownership_and_future_guard(self):
        self.post_payment(100)
        self.book()
        ap = self.a.appointments.get()
        self.client.force_login(self.other)
        self.assertEqual(
            self.client.get(reverse("result_form", args=[ap.pk])).status_code, 404
        )
        self.assertNotContains(
            self.client.get(reverse("appointments"), {"day": self.day.isoformat()}),
            "Can Demir",
        )
        self.client.force_login(self.exam)
        self.assertContains(
            self.client.get(reverse("appointments"), {"day": self.day.isoformat()}),
            "Can Demir",
        )
        self.assertContains(
            self.client.post(reverse("result_form", args=[ap.pk]), {"result": "Pass"}),
            "not saved",
        )
        ap.scheduled_at = timezone.now() - timedelta(hours=1)
        ap.save(update_fields=["scheduled_at"])
        self.assertEqual(
            self.client.post(
                reverse("result_form", args=[ap.pk]), {"result": "Fail"}
            ).status_code,
            302,
        )
        ap.refresh_from_db()
        self.assertEqual(ap.result, "Fail")
        self.assertIsNotNone(ap.recorded_at)
        self.assertContains(
            self.client.post(reverse("result_form", args=[ap.pk]), {"result": "Pass"}),
            "not saved",
        )
        ap.refresh_from_db()
        self.assertEqual(ap.result, "Fail")

    def test_end_to_end_license(self):
        self.assertContains(
            self.client.post(reverse("issuance"), {"application": self.a.pk}),
            "fee must be paid",
        )
        self.post_payment(100)
        self.assertContains(
            self.client.post(reverse("issuance"), {"application": self.a.pk}),
            "Pass Vision",
        )
        for i, test_type in enumerate(("Vision", "Theory", "Practical")):
            self.client.force_login(self.officer)
            self.assertEqual(
                self.book(test_type, slot=services.SLOTS[i]).status_code, 302
            )
            ap = self.a.appointments.filter(test_type=test_type).get()
            # Simulate time advancing past the booked exam.
            ap.scheduled_at = timezone.now() - timedelta(hours=i + 1)
            ap.save(update_fields=["scheduled_at"])
            self.client.force_login(self.exam)
            self.assertEqual(
                self.client.post(
                    reverse("result_form", args=[ap.pk]), {"result": "Pass"}
                ).status_code,
                302,
            )
        self.client.force_login(self.officer)
        self.assertContains(
            self.client.get(reverse("issuance"), {"application": self.a.pk}),
            "Ready to issue",
        )
        self.assertEqual(
            self.client.post(
                reverse("issuance"), {"application": self.a.pk}
            ).status_code,
            302,
        )
        self.a.refresh_from_db()
        self.assertEqual(self.a.status, "Completed")
        lic = License.objects.get(application=self.a)
        self.assertEqual(lic.expiry_date, expiry_for(lic.issue_date, 10))
        self.assertContains(
            self.client.post(reverse("issuance"), {"application": self.a.pk}),
            "Only pending",
        )
        self.assertEqual(License.objects.count(), 1)

    def test_cancel_blocks_workflow(self):
        self.client.post(reverse("application_cancel", args=[self.a.pk]))
        self.assertContains(self.post_payment(50), "Only pending")
        self.assertContains(self.book(), "Only pending")

    def test_failed_exam_can_be_rebooked(self):
        self.post_payment(100)
        self.book()
        ap = self.a.appointments.get()
        ap.scheduled_at = timezone.now() - timedelta(hours=1)
        ap.save(update_fields=["scheduled_at"])
        self.client.force_login(self.exam)
        self.client.post(reverse("result_form", args=[ap.pk]), {"result": "Fail"})
        self.client.force_login(self.officer)
        self.assertEqual(self.book(slot="10:00").status_code, 302)
        self.assertEqual(self.a.appointments.filter(test_type="Vision").count(), 2)

    def test_payment_requires_explicit_application_and_accepts_one_cent(self):
        r = self.client.post(reverse("payments"), {"amount": "0.01"})
        self.assertContains(r, "Select an application")
        self.assertFalse(self.a.payments.exists())
        self.assertEqual(self.post_payment("0.01").status_code, 302)
        self.assertEqual(self.a.paid_amount, Decimal("0.01"))

    def test_booking_conflict_between_applications(self):
        self.post_payment(100)
        self.book()
        other = Application.objects.create(
            person=self.p, license_class=self.k, required_fee=0
        )
        r = self.client.post(
            reverse("schedule"),
            {
                "application": other.pk,
                "examiner": self.exam.pk,
                "test_type": "Vision",
                "day": self.day.isoformat(),
                "slot": "09:00",
            },
        )
        self.assertContains(r, "already booked")
        self.assertFalse(other.appointments.exists())
