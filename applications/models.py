from decimal import Decimal

from django.db import models
from django.db.models import Sum
from django.utils import timezone

STATUSES = [(v, v) for v in ("Pending", "Completed", "Cancelled")]


class Application(models.Model):
    application_id = models.AutoField(primary_key=True)
    person = models.ForeignKey(
        "applicants.Person",
        on_delete=models.RESTRICT,
        db_index=False,
        related_name="applications",
    )
    license_class = models.ForeignKey(
        "licensing.LicenseClass",
        on_delete=models.RESTRICT,
        db_column="class_id",
        db_index=False,
        related_name="applications",
    )
    application_date = models.DateField(default=timezone.localdate)
    status = models.CharField(max_length=20, choices=STATUSES, default="Pending")
    required_fee = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        db_table = "applications"
        ordering = ["-application_id"]

    def __str__(self):
        return f"#{self.pk} · {self.person.full_name}"

    @property
    def paid_amount(self):
        if hasattr(self, "total_paid"):
            return self.total_paid
        return self.payments.aggregate(value=Sum("amount"))["value"] or Decimal("0")

    @property
    def is_paid(self):
        return self.paid_amount >= self.required_fee

    @property
    def balance(self):
        return max(Decimal("0"), self.required_fee - self.paid_amount)

    @property
    def next_test(self):
        return (
            self.appointments.filter(result__isnull=True)
            .order_by("scheduled_at")
            .first()
        )
