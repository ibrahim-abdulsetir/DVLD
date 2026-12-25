# Transfer Django model ownership; the approved database tables already exist.
import django.db.models.deletion
import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = [("applicants", "0001_initial"), ("licensing", "0002_roles")]
    operations = [
        migrations.SeparateDatabaseAndState(
            database_operations=[],
            state_operations=[
                migrations.CreateModel(
                    name="Application",
                    fields=[
                        (
                            "application_id",
                            models.AutoField(primary_key=True, serialize=False),
                        ),
                        (
                            "application_date",
                            models.DateField(default=django.utils.timezone.localdate),
                        ),
                        (
                            "status",
                            models.CharField(
                                choices=[
                                    ("Pending", "Pending"),
                                    ("Completed", "Completed"),
                                    ("Cancelled", "Cancelled"),
                                ],
                                default="Pending",
                                max_length=20,
                            ),
                        ),
                        (
                            "required_fee",
                            models.DecimalField(decimal_places=2, max_digits=10),
                        ),
                    ],
                    options={
                        "db_table": "applications",
                        "ordering": ["-application_id"],
                    },
                ),
                migrations.AddField(
                    model_name="application",
                    name="license_class",
                    field=models.ForeignKey(
                        db_column="class_id",
                        db_index=False,
                        on_delete=django.db.models.deletion.RESTRICT,
                        related_name="applications",
                        to="licensing.licenseclass",
                    ),
                ),
                migrations.AddField(
                    model_name="application",
                    name="person",
                    field=models.ForeignKey(
                        db_index=False,
                        on_delete=django.db.models.deletion.RESTRICT,
                        related_name="applications",
                        to="applicants.person",
                    ),
                ),
            ],
        )
    ]
