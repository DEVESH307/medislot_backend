# MediSlot Testing Evidence Guide

Use this guide to capture screenshots for the final report.

## Automated Test Evidence

Run:

```powershell
python E:\scaler\medislot_backend\manage.py test apps.accounts apps.doctors apps.appointments apps.analytics apps.core --settings=config.test_settings
```

Expected result:

```text
Ran 35 tests
OK
```

Screenshot this terminal output for the report.

## Django System Check

Run:

```powershell
python E:\scaler\medislot_backend\manage.py check
```

Expected result:

```text
System check identified no issues
```

## MySQL Table Evidence

Run:

```powershell
$env:MYSQL_PWD='MedislotPass123!'
mysql -u medislot_user medislot_db -e "SHOW TABLES;"
```

Screenshot the table list.

## Health API

Request:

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

## Login API

Request:

```text
POST http://127.0.0.1:8000/api/auth/login/
```

Body:

```json
{
  "identifier": "admin@medislot.test",
  "password": "AdminPass123"
}
```

Screenshot the token response.

## Doctor List API

Request:

```text
GET http://127.0.0.1:8000/api/doctors/
Authorization: Token <token>
```

Screenshot doctor profile response.

## Slot Search API

Request:

```text
GET http://127.0.0.1:8000/api/appointments/slots/?available=true
Authorization: Token <patient-token>
```

Screenshot available slot list.

## Booking API

Request:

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

Screenshot appointment reference and queue token.

## Waitlist API

Request:

```text
POST http://127.0.0.1:8000/api/appointments/waitlist/
Authorization: Token <patient-token>
```

Body:

```json
{
  "slot_id": 1,
  "symptoms": "Can take this slot if it opens"
}
```

Screenshot waitlist position.

## Analytics API

Request:

```text
GET http://127.0.0.1:8000/api/analytics/summary/?start_date=2026-05-11&end_date=2026-05-11
Authorization: Token <admin-token>
```

Screenshot metrics response.
