"""Keep existing PostgreSQL data and DDL while moving model ownership."""

import django.db.models.deletion
from django.db import migrations, models

MOVED_MODELS = {
    "person": "applicants",
    "application": "applications",
    "payment": "payments",
    "testappointment": "examinations",
}


def relabel(apps, schema_editor, reverse=False):
    ContentType = apps.get_model("contenttypes", "ContentType")
    manager = ContentType.objects.using(schema_editor.connection.alias)
    for model, feature in MOVED_MODELS.items():
        source, destination = (
            (feature, "licensing") if reverse else ("licensing", feature)
        )
        if not manager.filter(app_label=destination, model=model).exists():
            manager.filter(app_label=source, model=model).update(app_label=destination)


def forwards(apps, schema_editor):
    relabel(apps, schema_editor)


def backwards(apps, schema_editor):
    relabel(apps, schema_editor, reverse=True)


class Migration(migrations.Migration):
    dependencies = [
        ("licensing", "0002_roles"),
        ("payments", "0001_initial"),
        ("examinations", "0001_initial"),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            database_operations=[],
            state_operations=[
                migrations.AlterField(
                    model_name="license",
                    name="application",
                    field=models.OneToOneField(
                        on_delete=django.db.models.deletion.RESTRICT,
                        related_name="license",
                        to="applications.application",
                    ),
                ),
                migrations.DeleteModel(name="Payment"),
                migrations.DeleteModel(name="TestAppointment"),
                migrations.DeleteModel(name="Application"),
                migrations.DeleteModel(name="Person"),
            ],
        ),
        migrations.RunPython(forwards, backwards),
    ]
