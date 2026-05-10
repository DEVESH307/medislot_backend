# Feature Development Process: Concurrency-Safe Appointment Booking

The key backend feature of the MediSlot project is concurrency-safe appointment
booking. The goal is to ensure that two patients cannot book the same doctor
slot at the same time, even if requests arrive very close together.

## Problem Statement

In a healthcare booking system, a slot represents a limited resource. If two
patients submit booking requests for the same slot simultaneously, the backend
must guarantee that only one appointment is created. Without proper locking, two
requests could read the same slot as `AVAILABLE` and both create appointments,
causing overbooking and operational confusion at the clinic.

## API Request Payload

Endpoint:

```text
POST /api/appointments/bookings/
Authorization: Token <patient-token>
```

Payload:

```json
{
  "slot_id": 1,
  "symptoms": "Fever and headache"
}
```

## Backend Components Involved

| Layer | Component | Responsibility |
| --- | --- | --- |
| URL routing | `apps/appointments/urls.py` | Routes `/bookings/` requests |
| View layer | `AppointmentViewSet.create()` | Validates request and calls service |
| Serializer | `BookAppointmentSerializer` | Validates `slot_id` and symptoms |
| Service layer | `book_appointment()` | Performs transaction-safe booking |
| Database models | `AppointmentSlot`, `Appointment`, `AppointmentQueueCounter` | Store slot, booking, and queue-token data |

## Request Flow

1. Patient sends a POST request with `slot_id`.
2. DRF token authentication identifies the patient.
3. `BookAppointmentSerializer` verifies that the slot exists.
4. `book_appointment()` starts a database transaction using `transaction.atomic`.
5. The requested slot is fetched with `select_for_update`.
6. The backend verifies the slot is still `AVAILABLE`.
7. The backend checks whether the patient already has an overlapping appointment.
8. The doctor's daily queue counter row is locked or created.
9. The queue token is incremented.
10. A new `Appointment` record is created.
11. The slot status is changed to `BOOKED`.
12. The transaction commits.
13. The API returns the appointment reference and queue token.

## Flow Diagram

```mermaid
sequenceDiagram
    participant Patient
    participant API as Appointment API
    participant Service as Booking Service
    participant DB as MySQL Database

    Patient->>API: POST /api/appointments/bookings/
    API->>API: Validate token and payload
    API->>Service: book_appointment(patient, slot_id)
    Service->>DB: BEGIN TRANSACTION
    Service->>DB: SELECT slot FOR UPDATE
    DB-->>Service: Locked slot row
    Service->>Service: Check status == AVAILABLE
    Service->>DB: SELECT queue counter FOR UPDATE
    Service->>DB: Increment queue token
    Service->>DB: INSERT appointment
    Service->>DB: UPDATE slot status = BOOKED
    Service->>DB: COMMIT
    Service-->>API: Appointment object
    API-->>Patient: 201 Created with queue token
```

## MVC / MTV Mapping

Django follows the Model-Template-View pattern. Since this is a backend API, the
template layer is replaced by JSON serializers.

| Django Layer | MediSlot Implementation |
| --- | --- |
| Model | `AppointmentSlot`, `Appointment`, `AppointmentQueueCounter` |
| View | `AppointmentViewSet` |
| Serializer | `BookAppointmentSerializer`, `AppointmentSerializer` |
| Service | `book_appointment()` |
| URL Controller | DRF router in `apps/appointments/urls.py` |

## Concurrency Control

The booking service uses two important database safety mechanisms:

1. `transaction.atomic()` keeps the read-check-write sequence inside one
   transaction.
2. `select_for_update()` locks the selected slot row until the transaction
   finishes.

This means that if Request A locks the slot first, Request B must wait. When
Request A commits and changes the slot to `BOOKED`, Request B reads the updated
status and receives an error instead of creating another appointment.

## Queue Token Generation

Queue tokens are generated using the `AppointmentQueueCounter` table. Each
doctor/date pair has one counter row. The counter row is also locked with
`select_for_update()` before incrementing `last_token`.

Example:

| Doctor | Date | last_token before | New appointment token |
| --- | --- | --- | --- |
| Dr. Meera | 2026-05-11 | 0 | 1 |
| Dr. Meera | 2026-05-11 | 1 | 2 |
| Dr. Meera | 2026-05-11 | 2 | 3 |

This avoids duplicate queue tokens when multiple patients book different slots
for the same doctor on the same day.

## Error Handling

The booking API returns clear validation errors:

| Case | Response |
| --- | --- |
| Slot does not exist | `400 Bad Request` |
| Slot is booked | `400 Bad Request` |
| Slot is blocked | `400 Bad Request` |
| Doctor is not accepting appointments | `400 Bad Request` |
| Patient has overlapping appointment | `400 Bad Request` |
| Doctor/admin attempts booking as patient | `400 Bad Request` |

## Performance Optimization

Indexes were added on common slot and appointment lookup fields:

- `(doctor_profile, slot_date, status)` on appointment slots
- `(slot_date, status)` on appointment slots
- `(doctor_profile, appointment_date, status)` on appointments
- `(patient, status)` on appointments

These indexes support common workflows:

- Find available slots for a doctor/date.
- Show patient appointments.
- Show doctor schedule for a day.
- Calculate analytics by doctor and date.

## Testing

Automated tests verify:

- A patient can book an available slot.
- The slot changes to `BOOKED`.
- Booking the same slot twice fails.
- Queue tokens increment for the same doctor/date.
- Cancellation makes the slot available if nobody is waiting.
- Cancellation promotes the next waitlisted patient if one exists.

Test command:

```powershell
python E:\scaler\medislot_backend\manage.py test apps.accounts apps.doctors apps.appointments apps.analytics apps.core --settings=config.test_settings
```

Current result:

```text
Ran 35 tests
OK
```

## Report Metric

The project demonstrates correctness improvement rather than only time-based
optimization:

| Scenario | Without transaction locking | With transaction locking |
| --- | --- | --- |
| Two patients book same slot | Possible duplicate appointments | Only one booking succeeds |
| Queue token generation | Possible duplicate token under race condition | Unique token per doctor/date |
| Operational reliability | Manual correction may be required | Backend preserves consistency |
