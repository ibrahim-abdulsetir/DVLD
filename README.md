# DVLD — Driving License Management System

Sivas Science and Technology University · Computer Engineering  
Implementation: Ibrahim Abdulsetir (230201179)

A Django 5.2 / PostgreSQL server-rendered application based on the lecturer-approved Week 1 design. The original four design documents are retained unchanged under `docs/`. The design documents retain the original team names; Ibrahim is the sole implementation developer as stated in the handoff.

## Upgrade from the original single-app version

If the original DVLD is already working, you do **not** need a new database or a fresh seed.

1. Stop the old development server. Back up the existing PostgreSQL database (for example, using pgAdmin's Backup action), and keep the original source folder.
2. Extract this package into a **new folder**, rather than overwriting your previous project. If you made local changes, compare and merge them first.
3. Open the new `dvld/` folder, activate a Python virtual environment and install `requirements.txt`. Set the same database and Django environment variables as the original installation (see Quick start below).
4. Run:

   ```bash
   python manage.py migrate --plan
   python manage.py migrate
   python manage.py check
   python manage.py runserver
   ```

5. Sign in with your existing credentials and verify your data.

The new migrations transfer Django model ownership with state-only operations, not table creation, renaming or deletion. Content types are relabelled to preserve permission IDs on a normal upgrade. The original two migrations remain byte-for-byte unchanged. A PostgreSQL upgrade test on a separate seeded database verified preservation of domain and authentication records, table names, columns, constraints, indexes, age trigger/function, sequences and content type IDs. The supplied package is based on the previous delivered code, not any subsequent edits on your computer.

Do not run `03_schema.sql`, reset the database, run `seed_demo` on an occupied database, or migrate backwards to remove the original migrations.

## Quick start (new database only)

Requirements: Python 3.12 or later, PostgreSQL (tested with 16.2), pip.

Create an empty PostgreSQL database named `dvld` in pgAdmin or using `createdb -U postgres dvld`. Use an account that owns the database and can create tables. The test command also needs permission to create a temporary test database.

### Windows PowerShell

Open the extracted `dvld` folder (the folder containing `manage.py`).

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
# Edit .env with your local PostgreSQL password; set DVLD_DEMO_PASSWORD for non-interactive seeding.
python manage.py migrate
python .\02_seed.py
python manage.py runserver
```

If PowerShell blocks activation, run the commands with `.\.venv\Scripts\python.exe` instead of `python`.

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
# Edit .env with your local PostgreSQL password and set DVLD_DEMO_PASSWORD.
python manage.py migrate
python 02_seed.py
python manage.py runserver
```

The project loads variables from `.env` at startup. The `.env` file is local and ignored by Git; commit only `.env.example`. Environment variables already set in the shell take precedence over values in `.env`. The `02_seed.py` submission wrapper requires a local `DVLD_DEMO_PASSWORD`, so it never pauses for interactive input.

Open http://127.0.0.1:8000/. Bootstrap 5.3.8 is included locally, so the UI does not depend on a CDN.

### Demonstration accounts

`seed_demo` creates a repeatable fictional dataset for local development: 25 applicants and applications, 40 payments, 49 test appointments, and 15 licenses, along with all four license classes. It includes paid, partially paid, unpaid, pending, completed, cancelled, passed, failed, past, and future records. The command is safe to run more than once: it does not delete existing records or reset existing demo-account passwords. It prompts for a password only when it needs to create one or more demo accounts; set `DVLD_DEMO_PASSWORD` to provide it non-interactively.

| Username | Role |
| --- | --- |
| admin_demo | Administrator |
| officer_demo | Licensing Officer |
| examiner_demo | Examiner |

All newly created demo accounts use the password you choose. Seed data uses synthetic national-ID values and dates relative to the day the command first creates each record.

Alternatively, skip demo seeding, run `python manage.py createsuperuser`, sign in as the administrator and create staff accounts and license classes from their screens. Superusers with no DVLD group have Administrator access; ordinary staff must have exactly one DVLD group.

## Database strategy

Run **only** `python manage.py migrate` against a new project database. Do not separately run `docs/03_schema.sql`: it begins with destructive DROP statements and would conflict with migration ownership.

For the Week 2 SQL deliverable, `01_schema_updated.sql` is a create-only copy of the six domain tables and their constraints, indexes, trigger, and examiner foreign key. It depends on Django's `auth_user` table for examiner assignments, so start with a separate empty evaluation database (for example, `dvld_schema_demo`), configure `.env` to use it, and set a local `DVLD_DEMO_PASSWORD`. The sequence below creates the Django auth tables, builds the domain schema from the SQL file, synchronizes Django's migration history, and seeds data. Replace `postgres` with the `DB_USER` from `.env`; `psql` will prompt for its database password.

```powershell
$env:DB_NAME = "dvld_schema_demo"
python manage.py migrate auth
psql -U postgres -d $env:DB_NAME -v ON_ERROR_STOP=1 -f .\01_schema_updated.sql
python manage.py migrate licensing 0001 --fake
python manage.py migrate --fake-initial
python .\02_seed.py
```

The first command targets Django's authentication tables to provide `auth_user`; the SQL then creates the six domain tables. The fake-initial step records those already-created tables in Django's migration history before seeding. Do not run this sequence on the normal project database. The legacy `docs/03_schema.sql` is not this deliverable and must not be used; ordinary clones and upgrades should continue to use `python manage.py migrate`.

The initial Django migration executes the six CREATE TABLE statements, checks, four indexes, five foreign keys, trigger function and trigger from the approved DDL. It omits the destructive teardown on forward migration. It adds the planned sixth FK from test_appointments.examiner_id to auth_user.id using RESTRICT. Django's model state is synchronized in SeparateDatabaseAndState so Django does not recreate the tables with different defaults/identity behavior. Its reverse drops the six domain tables and the trigger function. Re-running migrate is safe; reverting the initial migration destroys its domain tables.

There are still exactly six DVLD tables and 29 columns. Django creates its own auth, session and migration tables. Django's password hashing is used throughout. Database values use the approved codes and statuses; descriptions and payment status are derived.

The existing SQL trigger validates age on insert and changes of person, class or application date. Other cross-table rules are enforced in transactional services: pending application; no overpayment, partial fees supported; fully paid before booking; Vision → Theory → Practical, retries allowed after failure; one unrecorded test per application; a booked examiner's start must be unique; only an assigned examiner can record a result after the start time and once; one license per application, full payment and three passes, issued and Completed atomically. Cancellation preserves history. The date/slot selection uses Europe/Istanbul and the five wireframe time slots. Duplicate pending applications are still permitted by the approved schema.

Deletion is limited to records without dependent history: applicants and license classes cannot be deleted once applications reference them; applications can be edited or deleted only while pending and before payments, tests or licenses exist; employees must be inactive and have no assigned tests. Superuser accounts and the final administrator account are protected. Payments, test results and issued licenses are retained as history.

No additional domain table or business feature was introduced. The approved wireframes guide the layout; form pages replace some inline editing mockups. The class validity rule at issuance determines expiry; historical expiry dates are retained. A direct SQL writer can still bypass Django-only cross-table workflow checks (other than the SQL trigger and documented database constraints). Do not grant database write credentials to normal staff.

## Run verification

```bash
python manage.py check
python manage.py makemigrations --check
python manage.py test
```

The test command creates and drops a separate `test_dvld` database. Tests exercise role boundaries, screen access, account management, safe deletion rules, masked applicant IDs, application creation, PostgreSQL constraints and trigger, payments, appointment scheduling, examiner ownership, result recording, license issuance, report aggregation/export and CSRF. The end-to-end test simulates the passage of time by moving booked appointments into the past.

See `FEATURE_CHECKLIST.md` for the screen mapping and `TEST_RESULTS.txt` for the verified run.

## Demonstration walkthrough

1. Sign in as Administrator. Review dashboard counts, employee filters, license classes and reports. Export a date-range report.
2. Sign in as Licensing Officer. Create an adult applicant, select a class, submit a pending application and define its required fee.
3. Record payment(s) until the fee is Paid. Open and print a receipt.
4. In Test Scheduling, select the pending application, Vision, an active examiner and a date. Check available times, then confirm a future slot.
5. Sign in as Examiner. Select the appointment date. The examiner can only see their own appointments and can record results at or after the scheduled time.
6. For a live demo without waiting, use the seeded exam that has already started. Record a Pass or Fail. After each required pass, the officer can book the next exam.
7. Select the already-completed sample application in License Issuance to see its issued license number. For a newly eligible pending application, issue the license to mark it Completed.

## Code structure — separation of concerns

The project is a **modular monolith**: one Django process and one PostgreSQL database, with clear feature ownership. Seven feature apps share a small eighth app for reusable infrastructure.

| Django app | Responsibility | Owned domain tables |
| --- | --- | --- |
| `accounts` | Authentication, employee management, roles and permissions | None; uses Django auth tables |
| `applicants` | People and applicant management | people |
| `applications` | Driving license applications, status and fee progress | applications |
| `payments` | Payment transactions and receipts | payments |
| `examinations` | Booking tests, examiner schedules and results | test_appointments |
| `licensing` | License classes, eligibility and issuance | license_classes, licenses |
| `reports` | Dashboard, aggregations and PDF export | None; read-only reporting |
| `core` | Shared form helpers, layout, Bootstrap assets, demo command and integration tests | None |

`config/` holds project settings and the root URL configuration. Each feature app owns its routes, views, forms and templates where needed; models are registered only in their owning app. The original licensing migrations remain in `licensing/migrations/` for migration compatibility.

Within features, responsibilities are separated as follows:

- **models.py**: ORM data mappings, relationships and model-level derived fields.
- **forms.py**: input parsing and validation.
- **services.py** (where workflows need it): business rules, transactional writes and concurrency guards.
- **selectors.py** (where reads benefit from reuse): application queries and report aggregations.
- **views.py**: request handling, role protection, calling forms/services and returning pages.
- **urls.py**: feature routing. Existing URL paths and names are unchanged.
- **templates/<app>/**: feature-specific presentation. Shared layout, form fields and Bootstrap live in `core`.
- **core/tests/**: cross-feature integration and security tests.

Example: payment submission → `payments.views` → `PaymentForm` → `payments.services.record_payment` → Django ORM → PostgreSQL. The service locks the application and checks payment eligibility before inserting payment; the view handles the response. License issuance similarly consults the application and examination rules before writing the license.

Feature apps reference related domain data via Django relationships and reuse public service helpers. Reporting combines reads across apps without owning duplicate data. There is no added repository layer or REST API: Django ORM already provides data access, and the approved interface is server-rendered. This keeps the project manageable for one developer.

## Production deployment notes

The runnable package targets local development and university demonstration. A public production deployment is not configured. Use a real strong `DJANGO_SECRET_KEY`, set `DJANGO_DEBUG=0`, configure `DJANGO_ALLOWED_HOSTS`, serve over HTTPS, configure a WSGI server and static file hosting, keep credentials out of Git, use restricted database privileges and a backup plan, and add deployment-specific logging and login rate limiting. Demo data must not be used in production.
