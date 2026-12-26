# DVLD approved feature checklist

The supplied design specifies six domain tables, three user roles and 12 screens. All four implementation milestones are included.

| Screen | Role | Implemented behavior | Route |
| --- | --- | --- | --- |
| 01 Login | Staff | Username/password hash verification, active status, generic invalid credentials, role redirect, POST logout | /login/ |
| 02 Admin Dashboard | Administrator | Active employees, classes, pending applications, today's unrecorded tests, role totals, quick links | /dashboard/ |
| 03 Employee Management | Administrator | Search, role/status filters, pagination, create, edit, hash credentials, M:N role assignment, activate/deactivate, delete only inactive accounts without test history, protect superusers and own account | /employees/ |
| 04 License Classes | Administrator | Search code/vehicle, list, counts, add/edit class, age and validity, delete only unused classes, automatic vehicle label | /classes/ |
| 05 Reports | Administrator | Inclusive dates, per-class status counts and totals including zero-count classes, PDF export | /reports/ |
| 06 Applicant Management | Licensing Officer | Search, masked national ID, details, pagination, add/edit, delete only applicants without applications, new application link | /people/ |
| 07 Application Management | Licensing Officer | Search/status filter, pagination, submit, edit or delete only empty pending drafts, derive payment status and next test, cancel Pending | /applications/ |
| 08 Test Scheduling | Licensing Officer | Select person/application, test type, active examiner, date and available fixed local slots, validate fee and conflicts, confirm | /schedule/ |
| 09 Payment Management | Licensing Officer | Search and payment-status filter, totals, partial payment, receipt selection and printing | /payments/ |
| 10 License Issuance | Licensing Officer | Applicant, payment and pass requirements, validity preview, duplicate prevention, atomic issuance and completion | /issuance/ |
| 11 Assigned Appointments | Examiner | Assigned appointments only, day navigation, test/status filters, counts, details, result link | /appointments/ |
| 12 Record Test Results | Examiner | Assigned appointment, applicant and class details, Pass/Fail, date/time guard, save once with recording timestamp | /results/<id>/record/ |

## Integrity and security

- [x] Six tables, 29 columns and generated identity keys.
- [x] Original 14 SQL CHECK constraints and four explicit indexes.
- [x] Original five restrictive foreign keys plus the planned examiner foreign key.
- [x] Existing SQL applicant-age function and trigger.
- [x] Django server-side role access, CSRF and POST-only writes.
- [x] Parameterized Django ORM queries; no user-supplied raw SQL.
- [x] Database transaction boundaries for paying, booking, recording and issuing.
- [x] Filtered report and PDF use the same aggregation.
- [x] Demo setup and automated tests.
- [x] Feature-based Django apps, separated forms/views/services and reusable shared components.
- [x] Tested migration from original single-app version without altering approved domain tables or losing seeded data.
- [ ] Public production deployment and lecturer-specific changes after implementation review, if required.

The earlier JAD review template remains unfilled in the supplied archive. The team reported lecturer approval; no instructor feedback was fabricated or added.
