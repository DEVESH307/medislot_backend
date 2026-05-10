# MediSlot API Reference

Base URL for local testing:

```text
http://127.0.0.1:8000
```

Protected endpoints use Django REST Framework token authentication:

```text
Authorization: Token <token>
```

## Health

### GET /api/health/

Purpose: checks whether the API is running.

Authentication: not required.

Expected response:

```json
{
  "status": "ok",
  "service": "MediSlot Backend",
  "message": "API is running"
}
```

## Authentication

### POST /api/auth/register/

Purpose: creates a patient or doctor user account. Public registration cannot
create admin accounts.

Authentication: not required.

Sample request:

```json
{
  "email": "patient@example.com",
  "password": "StrongPass123",
  "first_name": "Asha",
  "last_name": "Mehta",
  "phone_number": "9999999999"
}
```

Success: `201 Created`

### POST /api/auth/login/

Purpose: logs in using username or email and returns an API token.

Authentication: not required.

Sample request:

```json
{
  "identifier": "patient.asha@medislot.test",
  "password": "PatientPass123"
}
```

Success: `200 OK`

### POST /api/auth/logout/

Purpose: deletes the authenticated user's token.

Authentication: required.

Success: `200 OK`

### GET /api/auth/me/

Purpose: returns the authenticated user's profile.

Authentication: required.

Success: `200 OK`

## Doctor and Department Management

### GET /api/doctors/departments/

Purpose: lists departments.

Authentication: required.

### POST /api/doctors/departments/

Purpose: creates a department.

Authentication: admin only.

Sample request:

```json
{
  "name": "Cardiology",
  "description": "Heart care and cardiac consultation department."
}
```

### GET /api/doctors/

Purpose: lists doctors with optional filters.

Authentication: required.

Query parameters:

| Parameter | Purpose |
| --- | --- |
| department_id | Filter by department |
| specialization | Case-insensitive specialization search |
| accepting | true/false |
| max_fee | Maximum consultation fee |

Example:

```text
GET /api/doctors/?specialization=cardio&accepting=true&max_fee=1500
```

### POST /api/doctors/

Purpose: creates a doctor profile for an existing user.

Authentication: admin only.

Sample request:

```json
{
  "user": 2,
  "department": 1,
  "specialization": "Cardiologist",
  "license_number": "CARD-001",
  "qualification": "DM Cardiology",
  "experience_years": 10,
  "consultation_fee": "1200.00",
  "average_consultation_minutes": 30,
  "bio": "Senior cardiologist."
}
```

## Schedule and Slot Management

### POST /api/appointments/schedules/

Purpose: creates a weekly doctor availability schedule.

Authentication: admin or related doctor.

Sample request:

```json
{
  "doctor_profile": 1,
  "weekday": 0,
  "start_time": "09:00:00",
  "end_time": "12:00:00",
  "slot_duration_minutes": 30,
  "buffer_minutes": 0,
  "valid_from": "2026-05-11"
}
```

### POST /api/appointments/schedules/{id}/generate-slots/

Purpose: generates concrete appointment slots for a date range.

Authentication: admin or related doctor.

Sample request:

```json
{
  "start_date": "2026-05-11",
  "end_date": "2026-05-11"
}
```

### GET /api/appointments/slots/

Purpose: searches generated appointment slots.

Authentication: required.

Query parameters:

| Parameter | Purpose |
| --- | --- |
| doctor_id | Filter by doctor profile |
| department_id | Filter by department |
| specialization | Filter by specialization |
| date | Exact slot date |
| start_date | Start date |
| end_date | End date |
| available | true/false |
| status | AVAILABLE, BOOKED, or BLOCKED |

Example:

```text
GET /api/appointments/slots/?date=2026-05-11&available=true
```

### POST /api/appointments/slots/{id}/block/

Purpose: blocks a slot.

Authentication: admin or related doctor.

### POST /api/appointments/slots/{id}/unblock/

Purpose: unblocks a slot.

Authentication: admin or related doctor.

## Booking

### POST /api/appointments/bookings/

Purpose: books an available appointment slot.

Authentication: patient only.

Sample request:

```json
{
  "slot_id": 3,
  "symptoms": "Fever and headache"
}
```

Important behavior:

- The slot row is locked during booking.
- If the slot is already booked, the API returns `400 Bad Request`.
- A queue token is generated for the doctor/date.
- The slot status changes to `BOOKED`.

### GET /api/appointments/bookings/

Purpose: lists appointments visible to the authenticated user.

Authentication: required.

Visibility:

- Admin sees all appointments.
- Doctor sees appointments for their own profile.
- Patient sees only their own appointments.

### POST /api/appointments/bookings/{id}/cancel/

Purpose: cancels a scheduled appointment.

Authentication: appointment owner, related doctor, or admin through queryset
visibility rules.

Sample request:

```json
{
  "reason": "Patient unavailable"
}
```

If a waitlist entry exists for the slot, the next waiting patient is promoted.
If no waitlist entry exists, the slot becomes `AVAILABLE`.

## Waitlist

### POST /api/appointments/waitlist/

Purpose: joins the waitlist for a booked slot.

Authentication: patient only.

Sample request:

```json
{
  "slot_id": 1,
  "symptoms": "Can take this slot if it opens"
}
```

Rules:

- Patients cannot join waitlist for available slots.
- Patients cannot join waitlist for blocked slots.
- Duplicate active waitlist entries are rejected.

### GET /api/appointments/waitlist/

Purpose: lists waitlist entries visible to the authenticated user.

Authentication: required.

### POST /api/appointments/waitlist/{id}/cancel/

Purpose: cancels a waiting entry.

Authentication: waitlist owner, related doctor, or admin through queryset
visibility rules.

## Analytics

Analytics are available to admins and doctors. Patients receive `403 Forbidden`.

### GET /api/analytics/summary/

Purpose: returns aggregate appointment, slot, cancellation, and waitlist metrics.

Query parameters:

| Parameter | Purpose |
| --- | --- |
| start_date | Start date |
| end_date | End date |
| doctor_id | Optional doctor profile filter |

### GET /api/analytics/daily-bookings/

Purpose: returns appointment counts grouped by date.

### GET /api/analytics/doctor-utilization/

Purpose: returns per-doctor slot utilization and cancellation metrics.

### GET /api/analytics/waitlist/

Purpose: returns waitlist status and promotion metrics grouped by date.
