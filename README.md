# MediSlot Backend

MediSlot is a Django REST backend for smart healthcare appointment scheduling,
queue token generation, doctor schedule management, waitlisting, and admin
analytics.

## Tech Stack

- Python 3
- Django 5
- Django REST Framework
- MySQL

## Current Step

Step 1 sets up the project foundation:

- Django project configuration
- Modular app structure
- MySQL-ready environment configuration
- Custom user model with patient, doctor, and admin roles
- Health check API endpoint

Step 2 adds authentication:

- Public user registration
- Login with username or email
- Token-based API authentication
- Logout
- Authenticated profile read/update endpoint

Step 3 adds doctor management:

- Department CRUD for admins
- Doctor profile creation for admins
- Searchable doctor listing for authenticated users
- Doctor self-profile endpoint
- Role-based permission checks

Step 4 adds schedule and slot management:

- Doctor weekly availability schedules
- Automatic appointment slot generation
- Available slot search
- Doctor/admin slot blocking and unblocking

Step 5 adds appointment booking:

- Concurrency-safe booking using database transactions
- Slot row locking during booking
- Per-doctor daily queue token generation
- Appointment cancellation
- Patient/doctor/admin appointment views

Step 6 adds waitlist management:

- Patients can join a waitlist for booked slots
- Duplicate active waitlist entries are blocked
- Patients can cancel their own waitlist entries
- Cancellation promotes the next waiting patient automatically

Step 7 adds analytics:

- Appointment summary metrics
- Daily booking trends
- Doctor utilization
- Waitlist conversion metrics
- Admin/doctor-only analytics access

Step 8 adds local run support:

- MySQL setup documentation
- Idempotent demo data seed command
- Demo users and API tokens for Postman testing
- Smoke-test API flow

Step 9 adds deployment readiness:

- Production settings module
- Dockerfile and Docker Compose setup
- Production environment template
- AWS deployment guide
- Deployment checklist

Step 10 adds report preparation:

- Report draft mapped to the Scaler template sections
- Database schema documentation
- API reference
- Feature development process explanation
- Diagram sources
- Testing evidence guide
- Postman smoke-test collection

## Local Setup

1. Create a MySQL database named `medislot_db`.
2. Copy `.env.example` to `.env`.
3. Update the MySQL username and password in `.env`.
4. Install dependencies:

```bash
pip install -r requirements.txt
```

5. Run Django checks:

```bash
python manage.py check
```

6. Start the server:

```bash
python manage.py runserver
```

Health check:

```text
GET /api/health/
```

Authentication endpoints:

```text
POST /api/auth/register/
POST /api/auth/login/
POST /api/auth/logout/
GET  /api/auth/me/
PUT  /api/auth/me/
PATCH /api/auth/me/
```

Doctor and department endpoints:

```text
GET    /api/doctors/departments/
POST   /api/doctors/departments/
GET    /api/doctors/
POST   /api/doctors/
GET    /api/doctors/{id}/
PATCH  /api/doctors/{id}/
GET    /api/doctors/me/
PATCH  /api/doctors/me/
```

Schedule and slot endpoints:

```text
GET    /api/appointments/schedules/
POST   /api/appointments/schedules/
PATCH  /api/appointments/schedules/{id}/
POST   /api/appointments/schedules/{id}/generate-slots/
GET    /api/appointments/slots/
GET    /api/appointments/slots/{id}/
POST   /api/appointments/slots/{id}/block/
POST   /api/appointments/slots/{id}/unblock/
```

Appointment booking endpoints:

```text
GET    /api/appointments/bookings/
POST   /api/appointments/bookings/
GET    /api/appointments/bookings/{id}/
POST   /api/appointments/bookings/{id}/cancel/
```

Waitlist endpoints:

```text
GET    /api/appointments/waitlist/
POST   /api/appointments/waitlist/
GET    /api/appointments/waitlist/{id}/
POST   /api/appointments/waitlist/{id}/cancel/
```

Analytics endpoints:

```text
GET /api/analytics/summary/
GET /api/analytics/daily-bookings/
GET /api/analytics/doctor-utilization/
GET /api/analytics/waitlist/
```

Run tests without needing a local MySQL password:

```bash
python manage.py test --settings=config.test_settings
```

Local MySQL setup:

```text
docs/local_mysql_setup.md
```

API smoke test flow:

```text
docs/api_smoke_test.md
```

Deployment docs:

```text
docs/deployment_aws.md
docs/deployment_checklist.md
```

Production settings:

```bash
python manage.py check --settings=config.production_settings
```

Report package:

```text
docs/report/
```
