from django.contrib.auth import get_user_model
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from apps.doctors.models import Department, DoctorProfile

User = get_user_model()


class DoctorApiTests(APITestCase):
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

    def test_admin_can_create_department(self):
        admin = self.create_user("admin1", "admin@example.com", User.Role.ADMIN)
        self.authenticate(admin)

        response = self.client.post(
            "/api/doctors/departments/",
            {"name": "Cardiology", "description": "Heart care unit"},
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertTrue(Department.objects.filter(name="Cardiology").exists())

    def test_patient_cannot_create_department(self):
        patient = self.create_user("patient1", "patient@example.com", User.Role.PATIENT)
        self.authenticate(patient)

        response = self.client.post(
            "/api/doctors/departments/",
            {"name": "Dermatology"},
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_admin_can_create_doctor_profile_and_user_becomes_doctor(self):
        admin = self.create_user("admin1", "admin@example.com", User.Role.ADMIN)
        user = self.create_user("meera", "meera@example.com", User.Role.PATIENT)
        department = Department.objects.create(name="General Medicine")
        self.authenticate(admin)

        response = self.client.post(
            "/api/doctors/",
            {
                "user": user.id,
                "department": department.id,
                "specialization": "General Physician",
                "license_number": "MED-12345",
                "qualification": "MBBS",
                "experience_years": 8,
                "consultation_fee": "700.00",
                "average_consultation_minutes": 20,
                "bio": "Experienced primary care doctor.",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        user.refresh_from_db()
        self.assertEqual(user.role, User.Role.DOCTOR)
        self.assertTrue(DoctorProfile.objects.filter(user=user).exists())

    def test_patient_can_list_doctors_with_filters(self):
        patient = self.create_user("patient1", "patient@example.com", User.Role.PATIENT)
        doctor_user = self.create_user("doctor1", "doctor@example.com", User.Role.DOCTOR)
        department = Department.objects.create(name="ENT")
        DoctorProfile.objects.create(
            user=doctor_user,
            department=department,
            specialization="ENT Surgeon",
            license_number="ENT-900",
            qualification="MS ENT",
            experience_years=12,
            consultation_fee="900.00",
        )
        self.authenticate(patient)

        response = self.client.get(
            "/api/doctors/",
            {"specialization": "surgeon", "max_fee": "1000.00", "accepting": "true"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["specialization"], "ENT Surgeon")

    def test_doctor_can_update_own_profile_using_me_endpoint(self):
        doctor = self.create_user("doctor1", "doctor@example.com", User.Role.DOCTOR)
        department = Department.objects.create(name="Pediatrics")
        DoctorProfile.objects.create(
            user=doctor,
            department=department,
            specialization="Pediatrician",
            license_number="PED-111",
            qualification="MD Pediatrics",
            experience_years=5,
            consultation_fee="600.00",
        )
        self.authenticate(doctor)

        response = self.client.patch(
            "/api/doctors/me/",
            {"bio": "Child healthcare specialist.", "is_accepting_appointments": False},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["bio"], "Child healthcare specialist.")
        self.assertFalse(response.data["is_accepting_appointments"])
