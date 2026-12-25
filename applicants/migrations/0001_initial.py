# Transfer Django model ownership; the approved database tables already exist.
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = [("licensing", "0002_roles")]
    operations = [
        migrations.SeparateDatabaseAndState(
            database_operations=[],
            state_operations=[
                migrations.CreateModel(
                    name="Person",
                    fields=[
                        (
                            "person_id",
                            models.AutoField(primary_key=True, serialize=False),
                        ),
                        ("national_id", models.CharField(max_length=11, unique=True)),
                        ("full_name", models.CharField(max_length=100)),
                        ("birth_date", models.DateField()),
                    ],
                    options={
                        "db_table": "people",
                        "ordering": ["full_name", "person_id"],
                    },
                ),
            ],
        )
    ]
