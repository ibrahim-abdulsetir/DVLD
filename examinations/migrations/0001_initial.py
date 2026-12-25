# Transfer Django model ownership; the approved database tables already exist.
import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = [
        ("applications", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]
    operations = [
        migrations.SeparateDatabaseAndState(
            database_operations=[],
            state_operations=[
                migrations.CreateModel(
                    name="TestAppointment",
                    fields=[
                        (
                            "appointment_id",
                            models.AutoField(primary_key=True, serialize=False),
                        ),
                        (
                            "test_type",
                            models.CharField(
                                choices=[
                                    ("Vision", "Vision"),
                                    ("Theory", "Theory"),
                                    ("Practical", "Practical"),
                                ],
                                max_length=20,
                            ),
                        ),
                        ("scheduled_at", models.DateTimeField()),
                        (
                            "result",
                            models.CharField(
                                blank=True,
                                choices=[("Pass", "Pass"), ("Fail", "Fail")],
                                max_length=10,
                                null=True,
                            ),
                        ),
                        ("recorded_at", models.DateTimeField(blank=True, null=True)),
                        (
                            "application",
                            models.ForeignKey(
                                db_index=False,
                                on_delete=django.db.models.deletion.RESTRICT,
                                related_name="appointments",
                                to="applications.application",
                            ),
                        ),
                        (
                            "examiner",
                            models.ForeignKey(
                                db_index=False,
                                on_delete=django.db.models.deletion.RESTRICT,
                                related_name="assigned_tests",
                                to=settings.AUTH_USER_MODEL,
                            ),
                        ),
                    ],
                    options={
                        "db_table": "test_appointments",
                        "ordering": ["scheduled_at", "appointment_id"],
                        "unique_together": {("examiner", "scheduled_at")},
                    },
                ),
            ],
        )
    ]
