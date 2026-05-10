from datetime import date, time

from django.contrib.auth import get_user_model
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from apps.appointments.models import (
    Appointment,
    AppointmentSlot,
    DoctorSchedule,
    WaitlistEntry,
)
from apps.doctors.models import Department, DoctorProfile

User = get_user_model()


class ScheduleAndSlotApiTests(APITestCase):
    def authenticate(self, user):
        token, _ = Token.objects.get_or_create(user=user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")

    def create_user(self, username, email, role):
        return User.objects.create_user(
            username=username,
            email=email,
            password="StrongPass123",
            role=role,
        )

    def create_doctor_profile(self, username="doctor1", email="doctor@example.com"):
        doctor_user = self.create_user(username, email, User.Role.DOCTOR)
        department = Department.objects.create(name=f"General Medicine {username}")
        profile = DoctorProfile.objects.create(
            user=doctor_user,
            department=department,
            specialization="General Physician",
            license_number=f"LIC-{username}",
            qualification="MBBS",
            experience_years=6,
            consultation_fee="700.00",
        )
        return doctor_user, profile

    def test_admin_can_create_schedule_for_doctor(self):
        admin = self.create_user("admin1", "admin@example.com", User.Role.ADMIN)
        _, profile = self.create_doctor_profile()
        self.authenticate(admin)

        response = self.client.post(
            "/api/appointments/schedules/",
            {
                "doctor_profile": profile.id,
                "weekday": DoctorSchedule.Weekday.MONDAY,
                "start_time": "09:00:00",
                "end_time": "11:00:00",
                "slot_duration_minutes": 30,
                "buffer_minutes": 0,
                "valid_from": "2026-05-11",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(DoctorSchedule.objects.count(), 1)

    def test_doctor_cannot_create_schedule_for_another_doctor(self):
        doctor_user, _ = self.create_doctor_profile()
        _, other_profile = self.create_doctor_profile("doctor2", "doctor2@example.com")
        self.authenticate(doctor_user)

        response = self.client.post(
            "/api/appointments/schedules/",
            {
                "doctor_profile": other_profile.id,
                "weekday": DoctorSchedule.Weekday.MONDAY,
                "start_time": "09:00:00",
                "end_time": "10:00:00",
                "slot_duration_minutes": 30,
                "valid_from": "2026-05-11",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_generate_slots_for_schedule(self):
        doctor_user, profile = self.create_doctor_profile()
        schedule = DoctorSchedule.objects.create(
            doctor_profile=profile,
            weekday=DoctorSchedule.Weekday.MONDAY,
            start_time=time(9, 0),
            end_time=time(10, 0),
            slot_duration_minutes=30,
            valid_from=date(2026, 5, 11),
        )
        self.authenticate(doctor_user)

        response = self.client.post(
            f"/api/appointments/schedules/{schedule.id}/generate-slots/",
            {"start_date": "2026-05-11", "end_date": "2026-05-11"},
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["created_count"], 2)
        self.assertEqual(AppointmentSlot.objects.count(), 2)

    def test_patient_can_list_available_slots_with_filters(self):
        patient = self.create_user("patient1", "patient@example.com", User.Role.PATIENT)
        _, profile = self.create_doctor_profile()
        AppointmentSlot.objects.create(
            doctor_profile=profile,
            slot_date=date(2026, 5, 11),
            start_time=time(9, 0),
            end_time=time(9, 30),
            status=AppointmentSlot.Status.AVAILABLE,
        )
        AppointmentSlot.objects.create(
            doctor_profile=profile,
            slot_date=date(2026, 5, 11),
            start_time=time(9, 30),
            end_time=time(10, 0),
            status=AppointmentSlot.Status.BLOCKED,
        )
        self.authenticate(patient)

        response = self.client.get(
            "/api/appointments/slots/",
            {
                "doctor_id": profile.id,
                "date": "2026-05-11",
                "available": "true",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["status"], AppointmentSlot.Status.AVAILABLE)

    def test_doctor_can_block_and_unblock_own_slot(self):
        doctor_user, profile = self.create_doctor_profile()
        slot = AppointmentSlot.objects.create(
            doctor_profile=profile,
            slot_date=date(2026, 5, 11),
            start_time=time(9, 0),
            end_time=time(9, 30),
        )
        self.authenticate(doctor_user)

        block_response = self.client.post(f"/api/appointments/slots/{slot.id}/block/")
        self.assertEqual(block_response.status_code, 200)
        self.assertEqual(block_response.data["status"], AppointmentSlot.Status.BLOCKED)

        unblock_response = self.client.post(f"/api/appointments/slots/{slot.id}/unblock/")
        self.assertEqual(unblock_response.status_code, 200)
        self.assertEqual(unblock_response.data["status"], AppointmentSlot.Status.AVAILABLE)

    def test_patient_cannot_block_slot(self):
        patient = self.create_user("patient1", "patient@example.com", User.Role.PATIENT)
        _, profile = self.create_doctor_profile()
        slot = AppointmentSlot.objects.create(
            doctor_profile=profile,
            slot_date=date(2026, 5, 11),
            start_time=time(9, 0),
            end_time=time(9, 30),
        )
        self.authenticate(patient)

        response = self.client.post(f"/api/appointments/slots/{slot.id}/block/")

        self.assertEqual(response.status_code, 403)


class AppointmentBookingApiTests(APITestCase):
    def authenticate(self, user):
        token, _ = Token.objects.get_or_create(user=user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")

    def create_user(self, username, email, role):
        return User.objects.create_user(
            username=username,
            email=email,
            password="StrongPass123",
            role=role,
        )

    def create_doctor_profile(self):
        doctor_user = self.create_user("doctor1", "doctor@example.com", User.Role.DOCTOR)
        department = Department.objects.create(name="Cardiology")
        profile = DoctorProfile.objects.create(
            user=doctor_user,
            department=department,
            specialization="Cardiologist",
            license_number="CARD-001",
            qualification="DM Cardiology",
            experience_years=10,
            consultation_fee="1200.00",
        )
        return doctor_user, profile

    def create_slot(self, profile, start=time(9, 0), end=time(9, 30)):
        return AppointmentSlot.objects.create(
            doctor_profile=profile,
            slot_date=date(2026, 5, 11),
            start_time=start,
            end_time=end,
            status=AppointmentSlot.Status.AVAILABLE,
        )

    def test_patient_can_book_available_slot_and_get_queue_token(self):
        patient = self.create_user("patient1", "patient@example.com", User.Role.PATIENT)
        _, profile = self.create_doctor_profile()
        slot = self.create_slot(profile)
        self.authenticate(patient)

        response = self.client.post(
            "/api/appointments/bookings/",
            {"slot_id": slot.id, "symptoms": "Chest discomfort"},
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["queue_token"], 1)
        self.assertEqual(response.data["status"], Appointment.Status.SCHEDULED)
        self.assertEqual(response.data["slot"], slot.id)
        slot.refresh_from_db()
        self.assertEqual(slot.status, AppointmentSlot.Status.BOOKED)

    def test_same_slot_cannot_be_booked_twice(self):
        patient_one = self.create_user("patient1", "patient1@example.com", User.Role.PATIENT)
        patient_two = self.create_user("patient2", "patient2@example.com", User.Role.PATIENT)
        _, profile = self.create_doctor_profile()
        slot = self.create_slot(profile)

        self.authenticate(patient_one)
        first_response = self.client.post(
            "/api/appointments/bookings/",
            {"slot_id": slot.id},
            format="json",
        )
        self.assertEqual(first_response.status_code, 201)

        self.authenticate(patient_two)
        second_response = self.client.post(
            "/api/appointments/bookings/",
            {"slot_id": slot.id},
            format="json",
        )

        self.assertEqual(second_response.status_code, 400)
        self.assertEqual(Appointment.objects.filter(slot=slot).count(), 1)

    def test_queue_tokens_increment_for_same_doctor_and_date(self):
        patient_one = self.create_user("patient1", "patient1@example.com", User.Role.PATIENT)
        patient_two = self.create_user("patient2", "patient2@example.com", User.Role.PATIENT)
        _, profile = self.create_doctor_profile()
        slot_one = self.create_slot(profile, time(9, 0), time(9, 30))
        slot_two = self.create_slot(profile, time(9, 30), time(10, 0))

        self.authenticate(patient_one)
        first_response = self.client.post(
            "/api/appointments/bookings/",
            {"slot_id": slot_one.id},
            format="json",
        )

        self.authenticate(patient_two)
        second_response = self.client.post(
            "/api/appointments/bookings/",
            {"slot_id": slot_two.id},
            format="json",
        )

        self.assertEqual(first_response.status_code, 201)
        self.assertEqual(second_response.status_code, 201)
        self.assertEqual(first_response.data["queue_token"], 1)
        self.assertEqual(second_response.data["queue_token"], 2)

    def test_patient_can_cancel_own_appointment_and_slot_becomes_available(self):
        patient = self.create_user("patient1", "patient@example.com", User.Role.PATIENT)
        _, profile = self.create_doctor_profile()
        slot = self.create_slot(profile)
        self.authenticate(patient)

        booking_response = self.client.post(
            "/api/appointments/bookings/",
            {"slot_id": slot.id},
            format="json",
        )
        appointment_id = booking_response.data["id"]

        cancel_response = self.client.post(
            f"/api/appointments/bookings/{appointment_id}/cancel/",
            {"reason": "Not needed anymore"},
            format="json",
        )

        self.assertEqual(cancel_response.status_code, 200)
        self.assertEqual(cancel_response.data["status"], Appointment.Status.CANCELLED)
        slot.refresh_from_db()
        self.assertEqual(slot.status, AppointmentSlot.Status.AVAILABLE)

    def test_patient_cannot_cancel_another_patients_appointment(self):
        patient_one = self.create_user("patient1", "patient1@example.com", User.Role.PATIENT)
        patient_two = self.create_user("patient2", "patient2@example.com", User.Role.PATIENT)
        _, profile = self.create_doctor_profile()
        slot = self.create_slot(profile)

        self.authenticate(patient_one)
        booking_response = self.client.post(
            "/api/appointments/bookings/",
            {"slot_id": slot.id},
            format="json",
        )
        appointment_id = booking_response.data["id"]

        self.authenticate(patient_two)
        cancel_response = self.client.post(
            f"/api/appointments/bookings/{appointment_id}/cancel/",
            {"reason": "Trying to cancel someone else's booking"},
            format="json",
        )

        self.assertEqual(cancel_response.status_code, 404)

    def test_doctor_can_view_own_appointments(self):
        patient = self.create_user("patient1", "patient@example.com", User.Role.PATIENT)
        doctor_user, profile = self.create_doctor_profile()
        slot = self.create_slot(profile)
        self.authenticate(patient)
        self.client.post(
            "/api/appointments/bookings/",
            {"slot_id": slot.id},
            format="json",
        )

        self.authenticate(doctor_user)
        response = self.client.get("/api/appointments/bookings/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["doctor_profile"], profile.id)


class WaitlistApiTests(APITestCase):
    def authenticate(self, user):
        token, _ = Token.objects.get_or_create(user=user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")

    def create_user(self, username, email, role):
        return User.objects.create_user(
            username=username,
            email=email,
            password="StrongPass123",
            role=role,
        )

    def create_doctor_profile(self):
        doctor_user = self.create_user("doctor1", "doctor@example.com", User.Role.DOCTOR)
        department = Department.objects.create(name="Neurology")
        profile = DoctorProfile.objects.create(
            user=doctor_user,
            department=department,
            specialization="Neurologist",
            license_number="NEURO-001",
            qualification="DM Neurology",
            experience_years=9,
            consultation_fee="1400.00",
        )
        return doctor_user, profile

    def create_slot(self, profile):
        return AppointmentSlot.objects.create(
            doctor_profile=profile,
            slot_date=date(2026, 5, 11),
            start_time=time(9, 0),
            end_time=time(9, 30),
            status=AppointmentSlot.Status.AVAILABLE,
        )

    def book_slot(self, patient, slot):
        self.authenticate(patient)
        response = self.client.post(
            "/api/appointments/bookings/",
            {"slot_id": slot.id, "symptoms": "Initial booking"},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        return response

    def test_patient_can_join_waitlist_for_booked_slot(self):
        patient_one = self.create_user("patient1", "patient1@example.com", User.Role.PATIENT)
        patient_two = self.create_user("patient2", "patient2@example.com", User.Role.PATIENT)
        _, profile = self.create_doctor_profile()
        slot = self.create_slot(profile)
        self.book_slot(patient_one, slot)

        self.authenticate(patient_two)
        response = self.client.post(
            "/api/appointments/waitlist/",
            {"slot_id": slot.id, "symptoms": "Can take this slot if it opens"},
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["status"], WaitlistEntry.Status.WAITING)
        self.assertEqual(response.data["position"], 1)
        self.assertEqual(WaitlistEntry.objects.count(), 1)

    def test_patient_cannot_join_waitlist_for_available_slot(self):
        patient = self.create_user("patient1", "patient@example.com", User.Role.PATIENT)
        _, profile = self.create_doctor_profile()
        slot = self.create_slot(profile)
        self.authenticate(patient)

        response = self.client.post(
            "/api/appointments/waitlist/",
            {"slot_id": slot.id},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("slot_id", response.data)

    def test_duplicate_waitlist_entry_is_blocked(self):
        patient_one = self.create_user("patient1", "patient1@example.com", User.Role.PATIENT)
        patient_two = self.create_user("patient2", "patient2@example.com", User.Role.PATIENT)
        _, profile = self.create_doctor_profile()
        slot = self.create_slot(profile)
        self.book_slot(patient_one, slot)
        self.authenticate(patient_two)

        first_response = self.client.post(
            "/api/appointments/waitlist/",
            {"slot_id": slot.id},
            format="json",
        )
        second_response = self.client.post(
            "/api/appointments/waitlist/",
            {"slot_id": slot.id},
            format="json",
        )

        self.assertEqual(first_response.status_code, 201)
        self.assertEqual(second_response.status_code, 400)
        self.assertEqual(WaitlistEntry.objects.count(), 1)

    def test_patient_can_cancel_own_waitlist_entry(self):
        patient_one = self.create_user("patient1", "patient1@example.com", User.Role.PATIENT)
        patient_two = self.create_user("patient2", "patient2@example.com", User.Role.PATIENT)
        _, profile = self.create_doctor_profile()
        slot = self.create_slot(profile)
        self.book_slot(patient_one, slot)
        self.authenticate(patient_two)

        waitlist_response = self.client.post(
            "/api/appointments/waitlist/",
            {"slot_id": slot.id},
            format="json",
        )
        waitlist_id = waitlist_response.data["id"]

        cancel_response = self.client.post(
            f"/api/appointments/waitlist/{waitlist_id}/cancel/",
            {"reason": "No longer needed"},
            format="json",
        )

        self.assertEqual(cancel_response.status_code, 200)
        self.assertEqual(cancel_response.data["status"], WaitlistEntry.Status.CANCELLED)

    def test_cancelling_appointment_promotes_next_waitlisted_patient(self):
        patient_one = self.create_user("patient1", "patient1@example.com", User.Role.PATIENT)
        patient_two = self.create_user("patient2", "patient2@example.com", User.Role.PATIENT)
        _, profile = self.create_doctor_profile()
        slot = self.create_slot(profile)
        booking_response = self.book_slot(patient_one, slot)
        appointment_id = booking_response.data["id"]

        self.authenticate(patient_two)
        waitlist_response = self.client.post(
            "/api/appointments/waitlist/",
            {"slot_id": slot.id, "symptoms": "Promote me if available"},
            format="json",
        )
        waitlist_id = waitlist_response.data["id"]

        self.authenticate(patient_one)
        cancel_response = self.client.post(
            f"/api/appointments/bookings/{appointment_id}/cancel/",
            {"reason": "Cannot visit"},
            format="json",
        )

        self.assertEqual(cancel_response.status_code, 200)

        waitlist_entry = WaitlistEntry.objects.get(id=waitlist_id)
        self.assertEqual(waitlist_entry.status, WaitlistEntry.Status.PROMOTED)
        self.assertIsNotNone(waitlist_entry.promoted_appointment)
        self.assertEqual(waitlist_entry.promoted_appointment.patient, patient_two)
        self.assertEqual(waitlist_entry.promoted_appointment.queue_token, 2)

        slot.refresh_from_db()
        self.assertEqual(slot.status, AppointmentSlot.Status.BOOKED)

    def test_doctor_can_list_waitlist_entries_for_own_slots(self):
        patient_one = self.create_user("patient1", "patient1@example.com", User.Role.PATIENT)
        patient_two = self.create_user("patient2", "patient2@example.com", User.Role.PATIENT)
        doctor_user, profile = self.create_doctor_profile()
        slot = self.create_slot(profile)
        self.book_slot(patient_one, slot)
        self.authenticate(patient_two)
        self.client.post(
            "/api/appointments/waitlist/",
            {"slot_id": slot.id},
            format="json",
        )

        self.authenticate(doctor_user)
        response = self.client.get("/api/appointments/waitlist/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["doctor_profile"], profile.id)
