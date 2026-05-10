# API Smoke Test Flow

Run these after migrations and `seed_demo_data`.

## 1. Health Check

```text
GET http://127.0.0.1:8000/api/health/
```

Expected:

```json
{
  "status": "ok",
  "service": "MediSlot Backend",
  "message": "API is running"
}
```

## 2. Login

```text
POST http://127.0.0.1:8000/api/auth/login/
```

Body:

```json
{
  "identifier": "patient.asha@medislot.test",
  "password": "PatientPass123"
}
```

Copy the returned token.

## 3. List Doctors

```text
GET http://127.0.0.1:8000/api/doctors/
Authorization: Token <patient-token>
```

## 4. List Available Slots

```text
GET http://127.0.0.1:8000/api/appointments/slots/?available=true
Authorization: Token <patient-token>
```

## 5. Book A Slot

Use an available `slot_id` from step 4.

```text
POST http://127.0.0.1:8000/api/appointments/bookings/
Authorization: Token <patient-token>
```

Body:

```json
{
  "slot_id": 3,
  "symptoms": "Fever and headache"
}
```

## 6. View Analytics

Use the admin token printed by `seed_demo_data`.

```text
GET http://127.0.0.1:8000/api/analytics/summary/
Authorization: Token <admin-token>
```
