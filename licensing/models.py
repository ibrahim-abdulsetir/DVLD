from django.db import models
from django.utils import timezone

CLASSES = [("A", "Motorcycle"), ("B", "Car"), ("C", "Truck"), ("D", "Bus")]


class LicenseClass(models.Model):
    class_id = models.AutoField(primary_key=True)
    class_name = models.CharField(max_length=1, choices=CLASSES, unique=True)
    minimum_age = models.IntegerField()
    validity_years = models.IntegerField()

    class Meta:
        db_table = "license_classes"
        ordering = ["class_name"]

    def __str__(self):
        return f"{self.class_name} · {self.get_class_name_display()}"


class License(models.Model):
    license_id = models.AutoField(primary_key=True)
    application = models.OneToOneField(
        "applications.Application", on_delete=models.RESTRICT, related_name="license"
    )
    issue_date = models.DateField(default=timezone.localdate)
    expiry_date = models.DateField()

    class Meta:
        db_table = "licenses"
        ordering = ["-license_id"]
