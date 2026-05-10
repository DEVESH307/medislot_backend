# MediSlot Database Schema Design

This document describes the database schema used by the MediSlot backend. The
project uses MySQL as the primary database and Django ORM migrations to create
and evolve tables.

## Main Tables

### accounts_user

Purpose: stores users for all roles in the system.

Columns:

| Column | Description |
| --- | --- |
| id | Primary key |
| username | Unique username |
| email | Unique email address |
| password | Hashed password |
| first_name | User first name |
| last_name | User last name |
| role | PATIENT, DOCTOR, or ADMIN |
| phone_number | Optional phone number |
| is_staff | Django admin access flag |
| is_superuser | Django superuser flag |
| is_active | Active account flag |
| date_joined | Registration timestamp |

Primary Key: `id`

Important Constraints:

- Unique `username`
- Unique `email`

### doctors_department

Purpose: stores medical departments such as Cardiology, ENT, and Pediatrics.

Columns:

| Column | Description |
| --- | --- |
| id | Primary key |
| name | Unique department name |
| description | Department description |
| is_active | Active/inactive flag |
| created_at | Creation timestamp |
| updated_at | Last update timestamp |

Primary Key: `id`

Important Constraints:

- Unique `name`

### doctors_doctorprofile

Purpose: stores doctor-specific information linked to a user account.

Columns:

| Column | Description |
| --- | --- |
| id | Primary key |
| user_id | One-to-one reference to `accounts_user` |
| department_id | Foreign key to `doctors_department` |
| specialization | Doctor specialization |
| license_number | Unique medical license number |
| qualification | Doctor qualification |
| experience_years | Years of experience |
| consultation_fee | Consultation fee |
| average_consultation_minutes | Typical consultation duration |
| bio | Doctor profile summary |
| is_accepting_appointments | Whether booking is enabled |
| created_at | Creation timestamp |
| updated_at | Last update timestamp |

Primary Key: `id`

Foreign Keys:

- `user_id` references `accounts_user(id)`
- `department_id` references `doctors_department(id)`

Important Constraints:

- Unique `user_id`
- Unique `license_number`

Indexes:

- `(department_id, is_accepting_appointments)`
- `specialization`
- `consultation_fee`

### appointments_doctorschedule

Purpose: stores recurring weekly availability windows for doctors.

Columns:

| Column | Description |
| --- | --- |
| id | Primary key |
| doctor_profile_id | Foreign key to doctor profile |
| weekday | Integer weekday, Monday = 0 |
| start_time | Schedule start time |
| end_time | Schedule end time |
| slot_duration_minutes | Duration of each generated slot |
| buffer_minutes | Gap between generated slots |
| valid_from | Date from which schedule is active |
| valid_to | Optional end date |
| is_active | Active/inactive schedule flag |
| created_at | Creation timestamp |
| updated_at | Last update timestamp |

Primary Key: `id`

Foreign Keys:

- `doctor_profile_id` references `doctors_doctorprofile(id)`

Important Constraints:

- Unique `(doctor_profile_id, weekday, start_time, end_time, valid_from)`
- `end_time` must be after `start_time`
- `valid_to` cannot be before `valid_from`

Indexes:

- `(doctor_profile_id, weekday, is_active)`
- `(valid_from, valid_to)`

### appointments_appointmentslot

Purpose: stores concrete bookable slots generated from doctor schedules.

Columns:

| Column | Description |
| --- | --- |
| id | Primary key |
| doctor_profile_id | Foreign key to doctor profile |
| schedule_id | Optional foreign key to source schedule |
| slot_date | Slot date |
| start_time | Slot start time |
| end_time | Slot end time |
| status | AVAILABLE, BOOKED, or BLOCKED |
| created_at | Creation timestamp |
| updated_at | Last update timestamp |

Primary Key: `id`

Foreign Keys:

- `doctor_profile_id` references `doctors_doctorprofile(id)`
- `schedule_id` references `appointments_doctorschedule(id)`

Important Constraints:

- Unique `(doctor_profile_id, slot_date, start_time, end_time)`

Indexes:

- `(doctor_profile_id, slot_date, status)`
- `(slot_date, status)`

### appointments_appointmentqueuecounter

Purpose: stores the last generated queue token for each doctor on each date.

Columns:

| Column | Description |
| --- | --- |
| id | Primary key |
| doctor_profile_id | Foreign key to doctor profile |
| appointment_date | Appointment date |
| last_token | Last issued queue token |
| created_at | Creation timestamp |
| updated_at | Last update timestamp |

Primary Key: `id`

Foreign Keys:

- `doctor_profile_id` references `doctors_doctorprofile(id)`

Important Constraints:

- Unique `(doctor_profile_id, appointment_date)`

Indexes:

- `(doctor_profile_id, appointment_date)`

### appointments_appointment

Purpose: stores booked appointments.

Columns:

| Column | Description |
| --- | --- |
| id | Primary key |
| appointment_reference | Unique public appointment reference |
| patient_id | Foreign key to patient user |
| doctor_profile_id | Foreign key to doctor profile |
| slot_id | Foreign key to appointment slot |
| appointment_date | Appointment date |
| queue_token | Queue token for doctor/date |
| status | SCHEDULED, CANCELLED, COMPLETED, or NO_SHOW |
| symptoms | Patient symptoms |
| cancellation_reason | Optional cancellation reason |
| booked_at | Booking timestamp |
| cancelled_at | Optional cancellation timestamp |
| created_at | Creation timestamp |
| updated_at | Last update timestamp |

Primary Key: `id`

Foreign Keys:

- `patient_id` references `accounts_user(id)`
- `doctor_profile_id` references `doctors_doctorprofile(id)`
- `slot_id` references `appointments_appointmentslot(id)`

Important Constraints:

- Unique `appointment_reference`
- Unique `(doctor_profile_id, appointment_date, queue_token)`

Indexes:

- `(patient_id, status)`
- `(doctor_profile_id, appointment_date, status)`
- `(appointment_date, queue_token)`

### appointments_waitlistentry

Purpose: stores patient waitlist entries for already-booked slots.

Columns:

| Column | Description |
| --- | --- |
| id | Primary key |
| patient_id | Foreign key to patient user |
| doctor_profile_id | Foreign key to doctor profile |
| slot_id | Foreign key to appointment slot |
| status | WAITING, PROMOTED, CANCELLED, or EXPIRED |
| symptoms | Optional patient symptoms |
| promoted_appointment_id | Appointment created after promotion |
| joined_at | Waitlist join timestamp |
| promoted_at | Promotion timestamp |
| cancelled_at | Cancellation timestamp |
| created_at | Creation timestamp |
| updated_at | Last update timestamp |

Primary Key: `id`

Foreign Keys:

- `patient_id` references `accounts_user(id)`
- `doctor_profile_id` references `doctors_doctorprofile(id)`
- `slot_id` references `appointments_appointmentslot(id)`
- `promoted_appointment_id` references `appointments_appointment(id)`

Indexes:

- `(slot_id, status)`
- `(patient_id, status)`
- `(doctor_profile_id, status)`

## Cardinality of Relations

| Relationship | Cardinality |
| --- | --- |
| User to DoctorProfile | 1:0..1 |
| Department to DoctorProfile | 1:M |
| DoctorProfile to DoctorSchedule | 1:M |
| DoctorSchedule to AppointmentSlot | 1:M |
| DoctorProfile to AppointmentSlot | 1:M |
| User(Patient) to Appointment | 1:M |
| DoctorProfile to Appointment | 1:M |
| AppointmentSlot to Appointment | 1:M historically, only one active scheduled appointment at a time |
| DoctorProfile to AppointmentQueueCounter | 1:M |
| User(Patient) to WaitlistEntry | 1:M |
| AppointmentSlot to WaitlistEntry | 1:M |
| WaitlistEntry to promoted Appointment | 0..1:1 |

## Schema Design Rationale

The schema separates schedules from appointment slots. A schedule represents
recurring availability such as Monday 09:00 to 12:00, while slots are concrete
bookable records for a specific date and time. This design makes it possible to
generate slots in advance, search slots efficiently, block individual slots, and
book each slot through transactional locking.

The queue counter is separated from appointment records because queue-token
generation is a critical concurrent operation. Locking one counter row for a
doctor/date is simpler and safer than calculating the next token from all
existing appointments each time.

Waitlist entries are stored separately from appointments because a waiting
patient does not yet have a confirmed appointment. When a scheduled appointment
is cancelled, the first waiting entry is promoted into a new appointment while
the original cancelled appointment remains as historical data.
