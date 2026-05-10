from django.contrib.auth import get_user_model
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

User = get_user_model()


class AuthenticationApiTests(APITestCase):
    def test_patient_can_register_and_receive_token(self):
        response = self.client.post(
            "/api/auth/register/",
            {
                "email": "patient@example.com",
                "password": "StrongPass123",
                "first_name": "Asha",
                "last_name": "Mehta",
                "phone_number": "9999999999",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertIn("token", response.data)
        self.assertEqual(response.data["user"]["role"], User.Role.PATIENT)
        self.assertTrue(User.objects.filter(email="patient@example.com").exists())

    def test_public_registration_cannot_create_admin_user(self):
        response = self.client.post(
            "/api/auth/register/",
            {
                "email": "admin@example.com",
                "password": "StrongPass123",
                "role": User.Role.ADMIN,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("role", response.data)

    def test_user_can_login_with_email_and_access_profile(self):
        user = User.objects.create_user(
            username="doctor1",
            email="doctor@example.com",
            password="StrongPass123",
            role=User.Role.DOCTOR,
        )

        login_response = self.client.post(
            "/api/auth/login/",
            {"identifier": "doctor@example.com", "password": "StrongPass123"},
            format="json",
        )

        self.assertEqual(login_response.status_code, 200)
        token = login_response.data["token"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token}")

        profile_response = self.client.get("/api/auth/me/")

        self.assertEqual(profile_response.status_code, 200)
        self.assertEqual(profile_response.data["email"], user.email)
        self.assertEqual(profile_response.data["role"], User.Role.DOCTOR)

    def test_user_can_logout_and_token_is_deleted(self):
        user = User.objects.create_user(
            username="patient1",
            email="patient1@example.com",
            password="StrongPass123",
        )
        token = Token.objects.create(user=user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")

        response = self.client.post("/api/auth/logout/")

        self.assertEqual(response.status_code, 200)
        self.assertFalse(Token.objects.filter(user=user).exists())
