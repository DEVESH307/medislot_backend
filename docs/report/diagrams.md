# MediSlot Report Diagrams

These diagrams can be recreated in draw.io and pasted into the DOCX report.

## Use Case Diagram

```mermaid
flowchart LR
    Patient["Patient"]
    Doctor["Doctor"]
    Admin["Clinic Admin"]

    Register["Register / Login"]
    SearchDoctor["Search Doctors"]
    SearchSlot["Search Available Slots"]
    Book["Book Appointment"]
    CancelBooking["Cancel Appointment"]
    JoinWaitlist["Join Waitlist"]
    ViewAppointments["View Appointments"]

    ManageDept["Manage Departments"]
    ManageDoctor["Manage Doctor Profiles"]
    ManageSchedule["Manage Doctor Schedules"]
    GenerateSlots["Generate Slots"]
    BlockSlot["Block / Unblock Slots"]
    ViewAnalytics["View Analytics"]

    Patient --> Register
    Patient --> SearchDoctor
    Patient --> SearchSlot
    Patient --> Book
    Patient --> CancelBooking
    Patient --> JoinWaitlist
    Patient --> ViewAppointments

    Doctor --> ManageSchedule
    Doctor --> GenerateSlots
    Doctor --> BlockSlot
    Doctor --> ViewAppointments
    Doctor --> ViewAnalytics

    Admin --> ManageDept
    Admin --> ManageDoctor
    Admin --> ManageSchedule
    Admin --> GenerateSlots
    Admin --> BlockSlot
    Admin --> ViewAppointments
    Admin --> ViewAnalytics
```

## Class Diagram

```mermaid
classDiagram
    class User {
      id
      username
      email
      role
      phone_number
    }

    class Department {
      id
      name
      description
      is_active
    }

    class DoctorProfile {
      id
      specialization
      license_number
      qualification
      experience_years
      consultation_fee
      is_accepting_appointments
    }

    class DoctorSchedule {
      id
      weekday
      start_time
      end_time
      slot_duration_minutes
      valid_from
      valid_to
      is_active
    }

    class AppointmentSlot {
      id
      slot_date
      start_time
      end_time
      status
    }

    class Appointment {
      id
      appointment_reference
      appointment_date
      queue_token
      status
      symptoms
    }

    class AppointmentQueueCounter {
      id
      appointment_date
      last_token
    }

    class WaitlistEntry {
      id
      status
      symptoms
      joined_at
      promoted_at
    }

    User "1" --> "0..1" DoctorProfile
    Department "1" --> "many" DoctorProfile
    DoctorProfile "1" --> "many" DoctorSchedule
    DoctorSchedule "1" --> "many" AppointmentSlot
    DoctorProfile "1" --> "many" AppointmentSlot
    User "1" --> "many" Appointment
    DoctorProfile "1" --> "many" Appointment
    AppointmentSlot "1" --> "many" Appointment
    DoctorProfile "1" --> "many" AppointmentQueueCounter
    User "1" --> "many" WaitlistEntry
    AppointmentSlot "1" --> "many" WaitlistEntry
    WaitlistEntry "0..1" --> "1" Appointment
```

## Database Relationship Diagram

```mermaid
erDiagram
    accounts_user ||--o| doctors_doctorprofile : "doctor account"
    doctors_department ||--o{ doctors_doctorprofile : contains
    doctors_doctorprofile ||--o{ appointments_doctorschedule : owns
    appointments_doctorschedule ||--o{ appointments_appointmentslot : generates
    doctors_doctorprofile ||--o{ appointments_appointmentslot : has
    accounts_user ||--o{ appointments_appointment : books
    doctors_doctorprofile ||--o{ appointments_appointment : receives
    appointments_appointmentslot ||--o{ appointments_appointment : used_by
    doctors_doctorprofile ||--o{ appointments_appointmentqueuecounter : has
    accounts_user ||--o{ appointments_waitlistentry : joins
    appointments_appointmentslot ||--o{ appointments_waitlistentry : waits_for
    appointments_waitlistentry }o--o| appointments_appointment : promotes_to
```

## Deployment Diagram

```mermaid
flowchart TD
    Client["Client / Postman"]
    ALB["Application Load Balancer"]
    App["Django + Gunicorn on EC2 / Elastic Beanstalk / ECS"]
    RDS["Amazon RDS MySQL"]
    Logs["CloudWatch Logs"]
    Secrets["Secrets Manager / Parameter Store"]

    Client -->|HTTPS| ALB
    ALB --> App
    App --> RDS
    App --> Logs
    App --> Secrets
```
