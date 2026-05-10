from datetime import date, time

from django.contrib.auth import get_user_model
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from apps.appointments.models import Appointment, AppointmentSlot, WaitlistEntry
from apps.doctors.models import Department, DoctorProfile

User = get_user_model()


class AnalyticsApiTests(APITestCase):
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
        department = Department.objects.create(name=f"Analytics Department {username}")
        profile = DoctorProfile.objects.create(
            user=doctor_user,
            department=department,
            specialization="General Physician",
            license_number=f"AN-{username}",
            qualification="MBBS",
            experience_years=6,
            consultation_fee="700.00",
        )
        return doctor_user, profile

    def create_slot(self, profile, start, end, status):
        return AppointmentSlot.objects.create(
            doctor_profile=profile,
            slot_date=date(2026, 5, 11),
            start_time=start,
            end_time=end,
            status=status,
        )

    def create_appointment(self, patient, profile, slot, queue_token, status):
        return Appointment.objects.create(
            appointment_reference=f"MS-20260511-D{profile.id:04d}-Q{queue_token:03d}",
            patient=patient,
            doctor_profile=profile,
            slot=slot,
            appointment_date=slot.slot_date,
            queue_token=queue_token,
            status=status,
        )

    def seed_analytics_data(self):
        admin = self.create_user("admin1", "admin@example.com", User.Role.ADMIN)
        patient_one = self.create_user("patient1", "patient1@example.com", User.Role.PATIENT)
        patient_two = self.create_user("patient2", "patient2@example.com", User.Role.PATIENT)
        doctor_user, profile = self.create_doctor_profile()

        booked_slot = self.create_slot(
            profile,
            time(9, 0),
            time(9, 30),
            AppointmentSlot.Status.BOOKED,
        )
        available_slot = self.create_slot(
            profile,
            time(9, 30),
            time(10, 0),
            AppointmentSlot.Status.AVAILABLE,
        )
        blocked_slot = self.create_slot(
            profile,
            time(10, 0),
            time(10, 30),
            AppointmentSlot.Status.BLOCKED,
        )

        scheduled = self.create_appointment(
            patient_one,
            profile,
            booked_slot,
            1,
            Appointment.Status.SCHEDULED,
        )
        self.create_appointment(
            patient_two,
            profile,
            available_slot,
            2,
            Appointment.Status.CANCELLED,
        )
        WaitlistEntry.objects.create(
            patient=patient_two,
            doctor_profile=profile,
            slot=booked_slot,
            status=WaitlistEntry.Status.PROMOTED,
            promoted_appointment=scheduled,
        )
        WaitlistEntry.objects.create(
            patient=patient_one,
            doctor_profile=profile,
            slot=blocked_slot,
            status=WaitlistEntry.Status.WAITING,
        )

        return admin, doctor_user, patient_one, profile

    def test_admin_can_view_summary_metrics(self):
        admin, _, _, profile = self.seed_analytics_data()
        self.authenticate(admin)

        response = self.client.get(
            "/api/analytics/summary/",
            {
                "start_date": "2026-05-11",
                "end_date": "2026-05-11",
                "doctor_id": profile.id,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["total_appointments"], 2)
        self.assertEqual(response.data["scheduled_appointments"], 1)
        self.assertEqual(response.data["cancelled_appointments"], 1)
        self.assertEqual(response.data["total_slots"], 3)
        self.assertEqual(response.data["booked_slots"], 1)
        self.assertEqual(response.data["slot_utilization_percentage"], 33.33)
        self.assertEqual(response.data["waitlist_promotion_rate_percentage"], 50.0)

    def test_doctor_can_view_only_own_utilization(self):
        _, doctor_user, _, profile = self.seed_analytics_data()
        self.authenticate(doctor_user)

        response = self.client.get(
            "/api/analytics/doctor-utilization/",
            {
                "start_date": "2026-05-11",
                "end_date": "2026-05-11",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(response.data["results"][0]["doctor_profile_id"], profile.id)
        self.assertEqual(response.data["results"][0]["total_slots"], 3)

    def test_doctor_cannot_view_another_doctors_analytics(self):
        _, doctor_user, _, _ = self.seed_analytics_data()
        _, other_profile = self.create_doctor_profile("doctor2", "doctor2@example.com")
        self.authenticate(doctor_user)

        response = self.client.get(
            "/api/analytics/summary/",
            {
                "start_date": "2026-05-11",
                "end_date": "2026-05-11",
                "doctor_id": other_profile.id,
            },
        )

        self.assertEqual(response.status_code, 403)

    def test_patient_cannot_view_analytics(self):
        _, _, patient, _ = self.seed_analytics_data()
        self.authenticate(patient)

        response = self.client.get(
            "/api/analytics/summary/",
            {"start_date": "2026-05-11", "end_date": "2026-05-11"},
        )

        self.assertEqual(response.status_code, 403)

    def test_daily_bookings_endpoint_groups_by_date(self):
        admin, _, _, _ = self.seed_analytics_data()
        self.authenticate(admin)

        response = self.client.get(
            "/api/analytics/daily-bookings/",
            {"start_date": "2026-05-11", "end_date": "2026-05-11"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(response.data["results"][0]["total"], 2)
        self.assertEqual(response.data["results"][0]["cancelled"], 1)

    def test_waitlist_analytics_endpoint_groups_by_date(self):
        admin, _, _, _ = self.seed_analytics_data()
        self.authenticate(admin)

        response = self.client.get(
            "/api/analytics/waitlist/",
            {"start_date": "2026-05-11", "end_date": "2026-05-11"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["results"][0]["total"], 2)
        self.assertEqual(response.data["results"][0]["promoted"], 1)
        self.assertEqual(response.data["results"][0]["promotion_rate_percentage"], 50.0)
