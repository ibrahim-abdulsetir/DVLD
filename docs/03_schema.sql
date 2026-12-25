-- DVLD - Driving License Management System
-- PostgreSQL | 03_schema.sql

-- ==========================================
-- 1. Reset - drops existing tables and their data
-- ==========================================

DROP TABLE IF EXISTS payments CASCADE;
DROP TABLE IF EXISTS licenses CASCADE;
DROP TABLE IF EXISTS test_appointments CASCADE;
DROP TABLE IF EXISTS applications CASCADE;
DROP TABLE IF EXISTS license_classes CASCADE;
DROP TABLE IF EXISTS people CASCADE;

-- ==========================================
-- 2. PEOPLE
-- ==========================================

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
