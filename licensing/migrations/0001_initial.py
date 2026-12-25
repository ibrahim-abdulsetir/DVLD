# Database DDL from approved 03_schema.sql; model state matches the six tables.

import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models

DDL = """
CREATE TABLE people (
    person_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    national_id VARCHAR(11) NOT NULL UNIQUE,
    full_name VARCHAR(100) NOT NULL,
    birth_date DATE NOT NULL,
    CHECK(national_id ~ '^[0-9]{11}$'),
    CHECK(TRIM(full_name) <> ''),
    CHECK(birth_date <= CURRENT_DATE)
);

-- ==========================================
-- 3. LICENSE_CLASSES
-- ==========================================

CREATE TABLE license_classes (
    class_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    class_name VARCHAR(1) NOT NULL UNIQUE,
    minimum_age INTEGER NOT NULL,
    validity_years INTEGER NOT NULL,
    CHECK(class_name IN ('A','B','C','D')),
    CHECK(minimum_age >=18),
    CHECK(validity_years >0)
);

-- ==========================================
-- 4. APPLICATIONS
-- ==========================================

CREATE TABLE applications (
    application_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    person_id INTEGER NOT NULL,
    class_id INTEGER NOT NULL,
    application_date DATE NOT NULL DEFAULT CURRENT_DATE,
    status VARCHAR(20) NOT NULL DEFAULT 'Pending',
    required_fee DECIMAL(10,2) NOT NULL,
    CHECK(status IN ('Pending','Completed','Cancelled')),
    CHECK(required_fee >=0),
    FOREIGN KEY(person_id)
        REFERENCES people(person_id)
        ON DELETE RESTRICT
        ON UPDATE RESTRICT,
    FOREIGN KEY(class_id)
        REFERENCES license_classes(class_id)
        ON DELETE RESTRICT
        ON UPDATE RESTRICT
);

-- ==========================================
-- 5. TEST_APPOINTMENTS
-- ==========================================

CREATE TABLE test_appointments (
    appointment_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    application_id INTEGER NOT NULL,
    examiner_id INTEGER NOT NULL,
    test_type VARCHAR(20) NOT NULL,
    scheduled_at TIMESTAMPTZ NOT NULL,
    result VARCHAR(10),
    recorded_at TIMESTAMPTZ,
    CHECK(test_type IN ('Vision','Theory','Practical')),
    CHECK(result IN ('Pass','Fail')),
    CHECK((result IS NULL AND recorded_at IS NULL) OR (result IS NOT NULL AND recorded_at IS NOT NULL)),
    CHECK(recorded_at >= scheduled_at),
    UNIQUE(examiner_id,scheduled_at),
    FOREIGN KEY(application_id)
        REFERENCES applications(application_id)
        ON DELETE RESTRICT
        ON UPDATE RESTRICT
    -- examiner_id will reference Django's auth_user(id) after authentication migrations.
);

-- ==========================================
-- 6. LICENSES
-- ==========================================

CREATE TABLE licenses (
    license_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    application_id INTEGER NOT NULL UNIQUE,
    issue_date DATE NOT NULL DEFAULT CURRENT_DATE,
    expiry_date DATE NOT NULL,
    CHECK(expiry_date > issue_date),
    FOREIGN KEY(application_id)
        REFERENCES applications(application_id)
        ON DELETE RESTRICT
        ON UPDATE RESTRICT
);

-- ==========================================
-- 7. PAYMENTS
-- ==========================================

CREATE TABLE payments (
    payment_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    application_id INTEGER NOT NULL,
    amount DECIMAL(10,2) NOT NULL,
    payment_date TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK(amount >0),
    FOREIGN KEY(application_id)
        REFERENCES applications(application_id)
        ON DELETE RESTRICT
        ON UPDATE RESTRICT
);

-- ==========================================
-- 8. Indexes
-- ==========================================

CREATE INDEX idx_applications_person_id
ON applications(person_id);
CREATE INDEX idx_applications_class_id
ON applications(class_id);
CREATE INDEX idx_appointments_application_id
ON test_appointments(application_id);
CREATE INDEX idx_payments_application_id
ON payments(application_id);

-- ==========================================
-- 9. Validate applicant minimum age
-- ==========================================

CREATE OR REPLACE FUNCTION check_applicant_age()
RETURNS TRIGGER AS $$
DECLARE
    applicant_birth_date DATE;
    required_age INTEGER;
    applicant_age INTEGER;
BEGIN
    SELECT birth_date INTO applicant_birth_date
    FROM people WHERE person_id = NEW.person_id;

    SELECT minimum_age INTO required_age
    FROM license_classes WHERE class_id = NEW.class_id;

    applicant_age := EXTRACT(YEAR FROM AGE(NEW.application_date, applicant_birth_date));

    IF applicant_age < required_age THEN
        RAISE EXCEPTION 'Applicant does not meet the minimum age requirement';
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- ==========================================
-- 10. Create trigger
-- ==========================================

CREATE TRIGGER trg_check_applicant_age
BEFORE INSERT OR UPDATE OF person_id, class_id, application_date
ON applications
FOR EACH ROW
EXECUTE FUNCTION check_applicant_age();

ALTER TABLE test_appointments ADD CONSTRAINT fk_examiner
    FOREIGN KEY (examiner_id) REFERENCES auth_user(id)
    ON DELETE RESTRICT ON UPDATE RESTRICT;
"""

REVERSE_DDL = """
DROP TABLE payments;
DROP TABLE licenses;
DROP TABLE test_appointments;
DROP TABLE applications;
DROP TABLE license_classes;
DROP TABLE people;
DROP FUNCTION check_applicant_age();
"""


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    state_operations = [
        migrations.CreateModel(
            name="Application",
            fields=[
                ("application_id", models.AutoField(primary_key=True, serialize=False)),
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
                ("required_fee", models.DecimalField(decimal_places=2, max_digits=10)),
            ],
            options={
                "db_table": "applications",
                "ordering": ["-application_id"],
            },
        ),
        migrations.CreateModel(
            name="LicenseClass",
            fields=[
                ("class_id", models.AutoField(primary_key=True, serialize=False)),
                (
                    "class_name",
                    models.CharField(
                        choices=[
                            ("A", "Motorcycle"),
                            ("B", "Car"),
                            ("C", "Truck"),
                            ("D", "Bus"),
                        ],
                        max_length=1,
                        unique=True,
                    ),
                ),
                ("minimum_age", models.IntegerField()),
                ("validity_years", models.IntegerField()),
            ],
            options={
                "db_table": "license_classes",
                "ordering": ["class_name"],
            },
        ),
        migrations.CreateModel(
            name="Person",
            fields=[
                ("person_id", models.AutoField(primary_key=True, serialize=False)),
                ("national_id", models.CharField(max_length=11, unique=True)),
                ("full_name", models.CharField(max_length=100)),
                ("birth_date", models.DateField()),
            ],
            options={
                "db_table": "people",
                "ordering": ["full_name", "person_id"],
            },
        ),
        migrations.CreateModel(
            name="Payment",
            fields=[
                ("payment_id", models.AutoField(primary_key=True, serialize=False)),
                ("amount", models.DecimalField(decimal_places=2, max_digits=10)),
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
                        to="licensing.application",
                    ),
                ),
            ],
            options={
                "db_table": "payments",
                "ordering": ["-payment_date", "-payment_id"],
            },
        ),
        migrations.CreateModel(
            name="License",
            fields=[
                ("license_id", models.AutoField(primary_key=True, serialize=False)),
                (
                    "issue_date",
                    models.DateField(default=django.utils.timezone.localdate),
                ),
                ("expiry_date", models.DateField()),
                (
                    "application",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.RESTRICT,
                        related_name="license",
                        to="licensing.application",
                    ),
                ),
            ],
            options={
                "db_table": "licenses",
                "ordering": ["-license_id"],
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
                to="licensing.person",
            ),
        ),
        migrations.CreateModel(
            name="TestAppointment",
            fields=[
                ("appointment_id", models.AutoField(primary_key=True, serialize=False)),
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
                        to="licensing.application",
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
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            database_operations=[migrations.RunSQL(DDL, REVERSE_DDL)],
            state_operations=state_operations,
        )
    ]
