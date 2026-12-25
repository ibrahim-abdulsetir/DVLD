# Transfer Django model ownership; the approved database tables already exist.
import django.db.models.deletion
import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = [("applications", "0001_initial")]
    operations = [
        migrations.SeparateDatabaseAndState(
            database_operations=[],
            state_operations=[
                migrations.CreateModel(
                    name="Payment",
                    fields=[
                        (
                            "payment_id",
                            models.AutoField(primary_key=True, serialize=False),
                        ),
                        (
                            "amount",
                            models.DecimalField(decimal_places=2, max_digits=10),
                        ),
                        (
                            "payment_date",
                            models.DateTimeField(default=django.utils.timezone.now),
                        ),
                        (
                            "application",
                            models.ForeignKey(
                                db_index=False,
                                on_delete=django.db.models.deletion.RESTRICT,
                                related_name="payments",
                                to="applications.application",
                            ),
                        ),
                    ],
                    options={
                        "db_table": "payments",
                        "ordering": ["-payment_date", "-payment_id"],
                    },
                ),
            ],
        )
    ]
