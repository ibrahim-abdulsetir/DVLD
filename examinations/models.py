from django.conf import settings
from django.db import models

TESTS = [(v, v) for v in ("Vision", "Theory", "Practical")]
RESULTS = [(v, v) for v in ("Pass", "Fail")]


class TestAppointment(models.Model):
    appointment_id = models.AutoField(primary_key=True)
    application = models.ForeignKey(
        "applications.Application",
        on_delete=models.RESTRICT,
        db_index=False,
        related_name="appointments",
    )
    examiner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.RESTRICT,
        db_index=False,
        related_name="assigned_tests",
    )
    test_type = models.CharField(max_length=20, choices=TESTS)
    scheduled_at = models.DateTimeField()
    result = models.CharField(max_length=10, choices=RESULTS, null=True, blank=True)
    recorded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "test_appointments"
        ordering = ["scheduled_at", "appointment_id"]
        unique_together = [("examiner", "scheduled_at")]

    def __str__(self):
        return f"{self.test_type} / #{self.application_id} / {self.scheduled_at}"

    @property
    def display_status(self):
        return "Scheduled" if self.result is None else "Completed"
