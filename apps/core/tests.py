from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from rest_framework.authtoken.models import Token

from apps.appointments.models import Appointment, AppointmentSlot, WaitlistEntry
from apps.doctors.models import Department, DoctorProfile

User = get_user_model()


class SeedDemoDataCommandTests(TestCase):
    def test_seed_demo_data_creates_runnable_demo_records(self):
        call_command("seed_demo_data", slot_date="2026-05-11", verbosity=0)

        self.assertEqual(User.objects.count(), 5)
        self.assertEqual(Token.objects.count(), 5)
        self.assertTrue(Department.objects.filter(name="Cardiology").exists())
        self.assertEqual(DoctorProfile.objects.count(), 1)
        self.assertEqual(AppointmentSlot.objects.count(), 6)
        self.assertEqual(
            Appointment.objects.filter(status=Appointment.Status.SCHEDULED).count(),
            1,
        )
        self.assertEqual(
            Appointment.objects.filter(status=Appointment.Status.CANCELLED).count(),
            1,
        )
        self.assertEqual(
            WaitlistEntry.objects.filter(status=WaitlistEntry.Status.WAITING).count(),
            1,
        )

    def test_seed_demo_data_is_idempotent_for_same_date(self):
        call_command("seed_demo_data", slot_date="2026-05-11", verbosity=0)
        call_command("seed_demo_data", slot_date="2026-05-11", verbosity=0)

        self.assertEqual(User.objects.count(), 5)
        self.assertEqual(AppointmentSlot.objects.count(), 6)
        self.assertEqual(Appointment.objects.count(), 2)
        self.assertEqual(WaitlistEntry.objects.count(), 1)
