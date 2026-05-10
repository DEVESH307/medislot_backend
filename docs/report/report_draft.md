# Applied Software Project Report

## Title

MediSlot: Smart Healthcare Appointment, Queue, and Waitlist Management Backend

## Candidate Details

Student Name: `<Full Name of the Student>`

Scaler Mentee Email ID: `<Registered Scaler Email ID>`

Thesis Supervisor: Naman Bhalla

Date of Submission: `<DD/MM/YYYY>`

## Declaration Note

This project was implemented as an applied backend software project using
Python, Django, Django REST Framework, and MySQL. External references used for
framework behavior, deployment guidance, database locking, and cloud deployment
are listed in the References section. AI assistance was used for planning,
coding support, documentation drafting, and test guidance and should be
acknowledged if required by the academic policy.

# Abstract

MediSlot is a backend API system designed to manage healthcare appointment
scheduling for clinics and hospitals. The project addresses a common operational
problem in healthcare: patients need a reliable way to discover doctors, book
available consultation slots, receive queue tokens, and join waitlists when
preferred slots are already booked. Clinic administrators and doctors also need
tools to manage departments, doctor profiles, schedules, generated appointment
slots, cancellations, and utilization analytics.

The system was developed using Python Django, Django REST Framework, and MySQL.
It follows a modular backend architecture with separate apps for authentication,
doctor management, appointment scheduling, analytics, and core utilities. Token
authentication secures protected API endpoints. MySQL stores users, departments,
doctor profiles, recurring schedules, generated slots, appointments, queue
counters, waitlist entries, and analytics-ready data.

The most important technical feature is concurrency-safe appointment booking.
The backend uses database transactions and row-level locking to prevent two
patients from booking the same slot at the same time. Queue tokens are generated
using a doctor/date-specific counter row, which is locked during token
generation. This ensures that appointments remain consistent even under
simultaneous booking requests.

The project also includes waitlist promotion after cancellation, doctor/admin
slot blocking, analytics APIs, local MySQL setup, seed data, Docker deployment
support, and AWS deployment documentation. The result is a backend-heavy project
with practical healthcare relevance and clear reportable design decisions.

# Project Description

## Problem Statement

Hospitals and clinics often handle appointment scheduling through phone calls,
manual registers, or disconnected software tools. This can create duplicate
bookings, unclear queue order, missed cancellation opportunities, and limited
visibility into doctor utilization. A backend system is needed to manage
appointments consistently and provide reliable APIs for future web or mobile
clients.

## Project Objective

The objective of MediSlot is to build a backend-only appointment scheduling
system that supports:

- secure user authentication,
- role-based access for patients, doctors, and admins,
- doctor and department management,
- recurring doctor schedules,
- generated appointment slots,
- concurrency-safe appointment booking,
- queue token generation,
- waitlist management,
- cancellation and automatic waitlist promotion,
- admin and doctor analytics,
- MySQL persistence, and
- deployment-ready configuration.

## Scope

The current implementation focuses on backend APIs. It does not include a
frontend UI. The APIs can be tested using Postman, curl, or Django automated
tests. The backend is ready to be integrated with a frontend in the future.

## User Roles

| Role | Capabilities |
| --- | --- |
| Patient | Register, log in, view doctors, search slots, book appointments, cancel appointments, join waitlist |
| Doctor | Manage own schedule, generate slots, block/unblock own slots, view own appointments, view own analytics |
| Admin | Manage departments, doctor profiles, schedules, slots, all appointments, waitlists, and analytics |

# Requirement Gathering

## Functional Requirements

| Requirement ID | Requirement |
| --- | --- |
| FR-01 | Users can register and log in using token authentication |
| FR-02 | System supports patient, doctor, and admin roles |
| FR-03 | Admin can create and manage departments |
| FR-04 | Admin can create doctor profiles for users |
| FR-05 | Doctors/admins can create recurring availability schedules |
| FR-06 | Doctors/admins can generate appointment slots from schedules |
| FR-07 | Patients can search doctors and available slots |
| FR-08 | Patients can book available slots |
| FR-09 | System prevents duplicate booking of the same slot |
| FR-10 | System generates queue tokens per doctor per day |
| FR-11 | Patients can cancel scheduled appointments |
| FR-12 | Patients can join waitlist for booked slots |
| FR-13 | System promotes waitlisted patients after cancellation |
| FR-14 | Admins and doctors can view analytics |
| FR-15 | Demo data can be seeded for local testing |

## Non-Functional Requirements

| Requirement ID | Requirement |
| --- | --- |
| NFR-01 | APIs must be protected using token authentication |
| NFR-02 | Role-based permissions must restrict sensitive operations |
| NFR-03 | Booking must be transaction-safe |
| NFR-04 | Slot search should use indexed database fields |
| NFR-05 | Project must run with MySQL |
| NFR-06 | Project must include automated tests |
| NFR-07 | Deployment configuration must separate development and production settings |
| NFR-08 | The system should expose a health check endpoint |

## Use Cases

| Use Case | Actor | Description |
| --- | --- | --- |
| Register/Login | Patient, Doctor, Admin | User authenticates and receives token |
| Create Department | Admin | Admin creates medical department |
| Create Doctor Profile | Admin | Admin links doctor profile to user |
| Create Schedule | Doctor/Admin | Availability window is created |
| Generate Slots | Doctor/Admin | Concrete slots are generated |
| Search Slots | Patient | Patient searches open slots |
| Book Appointment | Patient | Patient books available slot |
| Join Waitlist | Patient | Patient joins booked slot waitlist |
| Cancel Appointment | Patient | Patient cancels own appointment |
| Auto Promote Waitlist | System | Waiting patient is promoted |
| View Analytics | Doctor/Admin | Metrics are returned |

# Class Diagrams

The main classes are:

- `User`
- `Department`
- `DoctorProfile`
- `DoctorSchedule`
- `AppointmentSlot`
- `AppointmentQueueCounter`
- `Appointment`
- `WaitlistEntry`

The diagram source is available in:

```text
docs/report/diagrams.md
```

Figure 1.1: MediSlot Class Diagram

Use the Mermaid class diagram from `diagrams.md` or recreate it in draw.io for
the final DOCX submission.

# Database Schema Design

The database schema is described fully in:

```text
docs/report/database_schema.md
```

The most important design choices are:

1. Users are stored in a custom Django user model with a `role` field.
2. Doctor-specific information is separated into `DoctorProfile`.
3. Recurring availability is stored in `DoctorSchedule`.
4. Concrete bookable slots are stored in `AppointmentSlot`.
5. Queue tokens are generated using `AppointmentQueueCounter`.
6. Actual bookings are stored in `Appointment`.
7. Waiting patients are stored in `WaitlistEntry`.

This schema supports normalization, referential integrity, indexed slot search,
and safe appointment booking.

# Feature Development Process

## Selected Feature

The selected key feature is:

Concurrency-Safe Appointment Booking with Queue Token Generation

This feature is selected because it is central to the system and demonstrates
real backend engineering concerns such as transactional consistency, locking,
validation, indexing, and correctness under simultaneous requests.

## Request Flow

Endpoint:

```text
POST /api/appointments/bookings/
```

Request:

```json
{
  "slot_id": 1,
  "symptoms": "Fever and headache"
}
```

Flow:

1. Patient sends booking request.
2. Token authentication identifies the patient.
3. Serializer validates the slot ID.
4. Service function starts a transaction.
5. Slot row is locked using `select_for_update()`.
6. Backend verifies that the slot is still available.
7. Backend checks for overlapping patient appointments.
8. Queue counter row is locked.
9. Queue token is incremented.
10. Appointment is created.
11. Slot is marked as booked.
12. Transaction commits.
13. API returns appointment reference and queue token.

## Implementation Files

| File | Purpose |
| --- | --- |
| `apps/appointments/views.py` | API layer |
| `apps/appointments/serializers.py` | Request/response validation |
| `apps/appointments/services.py` | Transactional booking logic |
| `apps/appointments/models.py` | Slot, appointment, queue counter models |
| `apps/appointments/tests.py` | Booking and waitlist tests |

## Optimization and Correctness

The project uses indexed database fields for slot and appointment queries. It
also uses row-level locking to solve a correctness problem that cannot be solved
reliably by application-level checks alone.

| Metric | Before locking | After locking |
| --- | --- | --- |
| Duplicate booking risk | Possible under simultaneous requests | Prevented |
| Duplicate queue token risk | Possible under race condition | Prevented |
| Slot state reliability | Weak under concurrency | Reliable |
| Test coverage | Not available | Covered by automated tests |

# Deployment Flow

## Local Deployment

Local deployment uses:

- Django development server,
- MySQL 8.0,
- `.env` environment variables,
- `seed_demo_data` management command.

Commands:

```powershell
python E:\scaler\medislot_backend\manage.py migrate
python E:\scaler\medislot_backend\manage.py seed_demo_data
python E:\scaler\medislot_backend\manage.py runserver
```

## Production Deployment

Production deployment uses:

- Django production settings,
- Gunicorn,
- MySQL database such as Amazon RDS,
- environment variables for secrets,
- HTTPS through a load balancer,
- CloudWatch or similar logging.

Recommended AWS flow:

1. User sends HTTPS request.
2. Application Load Balancer receives request.
3. Load balancer forwards request to Django app server.
4. Django app reads/writes data in RDS MySQL.
5. Logs are sent to CloudWatch.

Deployment documentation is available in:

```text
docs/deployment_aws.md
docs/deployment_checklist.md
```

# Technologies Used

## Python

Python is used as the programming language for backend development. It provides
strong ecosystem support, readability, and compatibility with Django.

## Django

Django is used as the backend web framework. It provides ORM, migrations,
authentication support, admin panel, settings management, and testing tools.

## Django REST Framework

Django REST Framework is used to build REST APIs. It provides serializers,
viewsets, routers, permissions, authentication classes, and test utilities.

## MySQL

MySQL is used as the primary relational database. It stores users, doctors,
schedules, slots, appointments, waitlists, and analytics data. InnoDB row-level
locking supports concurrency-safe booking.

## Docker

Docker files are included to containerize the API and MySQL services for
deployment or repeatable environment setup.

## AWS

AWS deployment can use EC2 or Elastic Beanstalk for the app server, RDS for
MySQL, security groups for network access, and CloudWatch for logs.

# Testing and Validation

Automated tests cover:

- authentication,
- doctor management,
- schedule creation,
- slot generation,
- booking,
- double-booking prevention,
- cancellation,
- waitlist promotion,
- analytics,
- seed data creation.

Command:

```powershell
python E:\scaler\medislot_backend\manage.py test apps.accounts apps.doctors apps.appointments apps.analytics apps.core --settings=config.test_settings
```

Current result:

```text
Ran 35 tests
OK
```

Manual API testing is documented in:

```text
docs/api_smoke_test.md
docs/report/api_reference.md
```

# Conclusion

MediSlot demonstrates how a backend system can solve a practical healthcare
scheduling problem using reliable API design, relational database modeling, and
transactional consistency. The project includes user authentication, role-based
authorization, doctor management, schedule and slot generation, appointment
booking, queue token generation, waitlist promotion, analytics, MySQL setup, and
deployment readiness.

The most important learning outcome is that backend correctness often depends
on database-level guarantees. For appointment booking, checking availability in
application code is not enough. The system must lock the slot row and queue
counter row inside a transaction to prevent race conditions.

Practical applications of this project include clinics, diagnostic centers,
hospitals, telemedicine platforms, and any system where limited appointment
slots must be booked reliably.

## Limitations

- The project currently has no frontend UI.
- Notifications through email/SMS are not implemented.
- Payment integration is not implemented.
- Redis caching is not yet added.
- Advanced doctor leave management can be added later.
- Real production deployment still requires cloud credentials and domain setup.

## Future Enhancements

- Add email/SMS notifications.
- Add Redis caching for slot search.
- Add payment gateway integration.
- Add doctor leave and holiday calendar.
- Add OpenAPI/Swagger documentation.
- Add frontend dashboard for patients, doctors, and admins.
- Add load testing for concurrent booking.

# References

See:

```text
docs/report/references.md
```
