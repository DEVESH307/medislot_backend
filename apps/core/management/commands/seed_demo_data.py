from datetime import time, timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from rest_framework.authtoken.models import Token

from apps.appointments.models import Appointment, AppointmentSlot, DoctorSchedule, WaitlistEntry
from apps.appointments.services import (
    book_appointment,
    cancel_appointment,
    generate_slots_for_schedule,
    join_waitlist,
)
from apps.doctors.models import Department, DoctorProfile

User = get_user_model()


class Command(BaseCommand):
    help = "Create demo MediSlot data for local API testing."

    def add_arguments(self, parser):
        parser.add_argument(
            "--date",
            dest="slot_date",
            help="Slot date in YYYY-MM-DD format. Defaults to the next Monday.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        self.verbosity = options.get("verbosity", 1)
        slot_date = self._resolve_slot_date(options.get("slot_date"))

        admin = self._ensure_user(
            username="admin",
            email="admin@medislot.test",
            password="AdminPass123",
            role=User.Role.ADMIN,
            first_name="MediSlot",
            last_name="Admin",
            is_staff=True,
            is_superuser=True,
        )
        doctor_user = self._ensure_user(
            username="doctor.meera",
            email="doctor.meera@medislot.test",
            password="DoctorPass123",
            role=User.Role.DOCTOR,
            first_name="Meera",
            last_name="Iyer",
            phone_number="9000000001",
        )
        patient_asha = self._ensure_user(
            username="patient.asha",
            email="patient.asha@medislot.test",
            password="PatientPass123",
            role=User.Role.PATIENT,
            first_name="Asha",
            last_name="Mehta",
            phone_number="9000000002",
        )
        patient_rohan = self._ensure_user(
            username="patient.rohan",
            email="patient.rohan@medislot.test",
            password="PatientPass123",
            role=User.Role.PATIENT,
            first_name="Rohan",
            last_name="Sharma",
            phone_number="9000000003",
        )
        patient_kavya = self._ensure_user(
            username="patient.kavya",
            email="patient.kavya@medislot.test",
            password="PatientPass123",
            role=User.Role.PATIENT,
            first_name="Kavya",
            last_name="Nair",
            phone_number="9000000004",
        )

        department, _ = Department.objects.get_or_create(
            name="Cardiology",
            defaults={"description": "Heart care and cardiac consultation department."},
        )
        doctor_profile, _ = DoctorProfile.objects.get_or_create(
            user=doctor_user,
            defaults={
                "department": department,
                "specialization": "Cardiologist",
                "license_number": "CARD-DEMO-001",
                "qualification": "DM Cardiology",
                "experience_years": 10,
                "consultation_fee": "1200.00",
                "average_consultation_minutes": 30,
                "bio": "Demo cardiologist for MediSlot local testing.",
            },
        )

        schedule, _ = DoctorSchedule.objects.get_or_create(
            doctor_profile=doctor_profile,
            weekday=slot_date.weekday(),
            start_time=time(9, 0),
            end_time=time(12, 0),
            valid_from=slot_date,
            defaults={
                "slot_duration_minutes": 30,
                "buffer_minutes": 0,
                "is_active": True,
            },
        )
        generation_result = generate_slots_for_schedule(schedule, slot_date, slot_date)
        slots = list(
            AppointmentSlot.objects.filter(
                doctor_profile=doctor_profile,
                slot_date=slot_date,
            ).order_by("start_time")
        )

        first_slot = slots[0]
        second_slot = slots[1]

        primary_booking = self._ensure_booking(
            patient=patient_asha,
            slot=first_slot,
            symptoms="Demo booking: chest discomfort.",
        )
        first_slot.refresh_from_db()
        self._ensure_waitlist(
            patient=patient_rohan,
            slot=first_slot,
            symptoms="Demo waitlist entry for the booked cardiology slot.",
        )

        cancelled_booking = self._ensure_cancelled_booking(
            patient=patient_kavya,
            slot=second_slot,
            symptoms="Demo booking that is cancelled for analytics.",
        )

        self._print_summary(
            slot_date=slot_date,
            users=[admin, doctor_user, patient_asha, patient_rohan, patient_kavya],
            doctor_profile=doctor_profile,
            schedule=schedule,
            generation_result=generation_result,
            primary_booking=primary_booking,
            cancelled_booking=cancelled_booking,
        )

    def _resolve_slot_date(self, value):
        if value:
            return timezone.datetime.strptime(value, "%Y-%m-%d").date()

        today = timezone.localdate()
        days_until_monday = (0 - today.weekday()) % 7
        if days_until_monday == 0:
            days_until_monday = 7
        return today + timedelta(days=days_until_monday)

    def _ensure_user(
        self,
        username,
        email,
        password,
        role,
        first_name,
        last_name,
        phone_number="",
        is_staff=False,
        is_superuser=False,
    ):
        user, created = User.objects.get_or_create(
            username=username,
            defaults={
                "email": email,
                "role": role,
                "first_name": first_name,
                "last_name": last_name,
                "phone_number": phone_number,
                "is_staff": is_staff,
                "is_superuser": is_superuser,
            },
        )
        changed_fields = []
        updates = {
            "email": email,
            "role": role,
            "first_name": first_name,
            "last_name": last_name,
            "phone_number": phone_number,
            "is_staff": is_staff,
            "is_superuser": is_superuser,
        }
        for field, value in updates.items():
            if getattr(user, field) != value:
                setattr(user, field, value)
                changed_fields.append(field)

        user.set_password(password)
        changed_fields.append("password")

        if changed_fields:
            user.save()

        Token.objects.get_or_create(user=user)
        return user

    def _ensure_booking(self, patient, slot, symptoms):
        existing = Appointment.objects.filter(
            patient=patient,
            slot=slot,
            status=Appointment.Status.SCHEDULED,
        ).first()
        if existing:
            return existing

        if slot.status == AppointmentSlot.Status.AVAILABLE:
            return book_appointment(patient=patient, slot_id=slot.id, symptoms=symptoms)

        return Appointment.objects.filter(patient=patient, slot=slot).first()

    def _ensure_cancelled_booking(self, patient, slot, symptoms):
        existing = Appointment.objects.filter(patient=patient, slot=slot).first()
        if existing:
            return existing

        if slot.status != AppointmentSlot.Status.AVAILABLE:
            return None

        appointment = book_appointment(patient=patient, slot_id=slot.id, symptoms=symptoms)
        return cancel_appointment(
            appointment=appointment,
            reason="Demo cancellation for analytics metrics.",
        )

    def _ensure_waitlist(self, patient, slot, symptoms):
        existing = WaitlistEntry.objects.filter(patient=patient, slot=slot).first()
        if existing:
            return existing

        if slot.status == AppointmentSlot.Status.BOOKED:
            return join_waitlist(patient=patient, slot_id=slot.id, symptoms=symptoms)

        return None

    def _print_summary(
        self,
        slot_date,
        users,
        doctor_profile,
        schedule,
        generation_result,
        primary_booking,
        cancelled_booking,
    ):
        if self.verbosity == 0:
            return

        self.stdout.write(self.style.SUCCESS("MediSlot demo data is ready."))
        self.stdout.write("")
        self.stdout.write(f"Demo date: {slot_date}")
        self.stdout.write(f"Doctor profile id: {doctor_profile.id}")
        self.stdout.write(f"Schedule id: {schedule.id}")
        self.stdout.write(
            "Slots generated: "
            f"{generation_result['created_count']} new, "
            f"{generation_result['existing_count']} existing"
        )

        if primary_booking:
            self.stdout.write(
                f"Primary booking id: {primary_booking.id}, "
                f"reference: {primary_booking.appointment_reference}"
            )
        if cancelled_booking:
            self.stdout.write(
                f"Cancelled demo booking id: {cancelled_booking.id}, "
                f"status: {cancelled_booking.status}"
            )

        self.stdout.write("")
        self.stdout.write("Demo credentials and tokens:")
        for user in users:
            token = Token.objects.get(user=user)
            self.stdout.write(
                f"- {user.role}: {user.email} / "
                f"{self._password_for_role(user.role)} / Token {token.key}"
            )

    def _password_for_role(self, role):
        if role == User.Role.ADMIN:
            return "AdminPass123"
        if role == User.Role.DOCTOR:
            return "DoctorPass123"
        return "PatientPass123"
