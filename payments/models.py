from django.db import models
from django.utils import timezone


class Payment(models.Model):
    payment_id = models.AutoField(primary_key=True)
    application = models.ForeignKey(
        "applications.Application",
        on_delete=models.RESTRICT,
        db_index=False,
        related_name="payments",
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_date = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "payments"
        ordering = ["-payment_date", "-payment_id"]
