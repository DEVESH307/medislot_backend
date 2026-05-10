from datetime import date, datetime, timedelta

from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.appointments.models import (
    Appointment,
    AppointmentQueueCounter,
    AppointmentSlot,
    WaitlistEntry,
)

User = get_user_model()


def generate_slots_for_schedule(schedule, start_date, end_date):
    created_count = 0
    existing_count = 0
    generated_slot_ids = []
    current_date = start_date

    while current_date <= end_date:
        if _schedule_applies_on_date(schedule, current_date):
            result = _generate_slots_for_date(schedule, current_date)
            created_count += result["created_count"]
            existing_count += result["existing_count"]
            generated_slot_ids.extend(result["slot_ids"])
        current_date += timedelta(days=1)

    return {
        "created_count": created_count,
        "existing_count": existing_count,
        "slot_ids": generated_slot_ids,
    }


def _schedule_applies_on_date(schedule, slot_date):
    if not schedule.is_active:
        return False
    if slot_date.weekday() != schedule.weekday:
        return False
    if slot_date < schedule.valid_from:
        return False
    if schedule.valid_to and slot_date > schedule.valid_to:
        return False
    return True


def _generate_slots_for_date(schedule, slot_date):
    created_count = 0
    existing_count = 0
    slot_ids = []

    slot_duration = timedelta(minutes=schedule.slot_duration_minutes)
    buffer_duration = timedelta(minutes=schedule.buffer_minutes)
    cursor = datetime.combine(date.min, schedule.start_time)
    schedule_end = datetime.combine(date.min, schedule.end_time)

    while cursor + slot_duration <= schedule_end:
        slot_start = cursor.time().replace(microsecond=0)
        slot_end = (cursor + slot_duration).time().replace(microsecond=0)

        slot, created = AppointmentSlot.objects.get_or_create(
            doctor_profile=schedule.doctor_profile,
            slot_date=slot_date,
            start_time=slot_start,
            end_time=slot_end,
            defaults={
                "schedule": schedule,
                "status": AppointmentSlot.Status.AVAILABLE,
            },
        )

        if created:
            created_count += 1
        else:
            existing_count += 1

        slot_ids.append(slot.id)
        cursor += slot_duration + buffer_duration

    return {
        "created_count": created_count,
        "existing_count": existing_count,
        "slot_ids": slot_ids,
    }


@transaction.atomic
def book_appointment(patient, slot_id, symptoms=""):
    if getattr(patient, "role", None) != User.Role.PATIENT:
        raise ValidationError({"detail": "Only patients can book appointments."})

    slot = (
        AppointmentSlot.objects.select_for_update()
        .select_related("doctor_profile", "doctor_profile__user")
        .get(id=slot_id)
    )

    if slot.status != AppointmentSlot.Status.AVAILABLE:
        raise ValidationError({"slot_id": "This slot is not available for booking."})

    return _create_appointment_for_locked_slot(
        patient=patient,
        slot=slot,
        symptoms=symptoms,
    )


@transaction.atomic
def join_waitlist(patient, slot_id, symptoms=""):
    if getattr(patient, "role", None) != User.Role.PATIENT:
        raise ValidationError({"detail": "Only patients can join a waitlist."})

    slot = (
        AppointmentSlot.objects.select_for_update()
        .select_related("doctor_profile", "doctor_profile__user")
        .get(id=slot_id)
    )

    if slot.status == AppointmentSlot.Status.AVAILABLE:
        raise ValidationError({"slot_id": "This slot is available. Book it directly."})
    if slot.status == AppointmentSlot.Status.BLOCKED:
        raise ValidationError({"slot_id": "Blocked slots do not accept waitlist entries."})

    already_booked = Appointment.objects.filter(
        patient=patient,
        slot=slot,
        status=Appointment.Status.SCHEDULED,
    ).exists()
    if already_booked:
        raise ValidationError({"slot_id": "Patient already has this appointment booked."})

    existing_waitlist = WaitlistEntry.objects.filter(
        patient=patient,
        slot=slot,
        status=WaitlistEntry.Status.WAITING,
    ).exists()
    if existing_waitlist:
        raise ValidationError({"slot_id": "Patient is already waiting for this slot."})

    return WaitlistEntry.objects.create(
        patient=patient,
        doctor_profile=slot.doctor_profile,
        slot=slot,
        symptoms=symptoms,
    )


@transaction.atomic
def cancel_waitlist_entry(waitlist_entry):
    waitlist_entry = WaitlistEntry.objects.select_for_update().get(id=waitlist_entry.id)

    if waitlist_entry.status != WaitlistEntry.Status.WAITING:
        raise ValidationError({"detail": "Only waiting entries can be cancelled."})

    waitlist_entry.status = WaitlistEntry.Status.CANCELLED
    waitlist_entry.cancelled_at = timezone.now()
    waitlist_entry.save(update_fields=["status", "cancelled_at", "updated_at"])
    return waitlist_entry


def _create_appointment_for_locked_slot(patient, slot, symptoms=""):
    if not slot.doctor_profile.is_accepting_appointments:
        raise ValidationError({"slot_id": "This doctor is not accepting appointments."})

    has_overlapping_appointment = Appointment.objects.filter(
        patient=patient,
        appointment_date=slot.slot_date,
        status=Appointment.Status.SCHEDULED,
        slot__start_time__lt=slot.end_time,
        slot__end_time__gt=slot.start_time,
    ).exists()
    if has_overlapping_appointment:
        raise ValidationError(
            {"slot_id": "Patient already has an appointment during this time."}
        )

    counter, _ = (
        AppointmentQueueCounter.objects.select_for_update()
        .get_or_create(
            doctor_profile=slot.doctor_profile,
            appointment_date=slot.slot_date,
            defaults={"last_token": 0},
        )
    )
    counter.last_token += 1
    counter.save(update_fields=["last_token", "updated_at"])

    appointment = Appointment.objects.create(
        appointment_reference=_build_appointment_reference(slot, counter.last_token),
        patient=patient,
        doctor_profile=slot.doctor_profile,
        slot=slot,
        appointment_date=slot.slot_date,
        queue_token=counter.last_token,
        symptoms=symptoms,
    )

    slot.status = AppointmentSlot.Status.BOOKED
    slot.save(update_fields=["status", "updated_at"])

    return appointment


@transaction.atomic
def cancel_appointment(appointment, reason=""):
    appointment = (
        Appointment.objects.select_for_update()
        .select_related("slot")
        .get(id=appointment.id)
    )

    if appointment.status != Appointment.Status.SCHEDULED:
        raise ValidationError({"detail": "Only scheduled appointments can be cancelled."})

    slot = AppointmentSlot.objects.select_for_update().get(id=appointment.slot_id)

    appointment.status = Appointment.Status.CANCELLED
    appointment.cancellation_reason = reason
    appointment.cancelled_at = timezone.now()
    appointment.save(
        update_fields=[
            "status",
            "cancellation_reason",
            "cancelled_at",
            "updated_at",
        ]
    )

    promoted_appointment = _promote_next_waitlisted_patient(slot)
    if promoted_appointment is None:
        slot.status = AppointmentSlot.Status.AVAILABLE
        slot.save(update_fields=["status", "updated_at"])

    return appointment


def _promote_next_waitlisted_patient(slot):
    waitlist_entries = (
        WaitlistEntry.objects.select_for_update()
        .select_related("patient")
        .filter(slot=slot, status=WaitlistEntry.Status.WAITING)
        .order_by("joined_at", "id")
    )

    for entry in waitlist_entries:
        try:
            slot.status = AppointmentSlot.Status.AVAILABLE
            promoted_appointment = _create_appointment_for_locked_slot(
                patient=entry.patient,
                slot=slot,
                symptoms=entry.symptoms,
            )
        except ValidationError:
            entry.status = WaitlistEntry.Status.EXPIRED
            entry.cancelled_at = timezone.now()
            entry.save(update_fields=["status", "cancelled_at", "updated_at"])
            continue

        entry.status = WaitlistEntry.Status.PROMOTED
        entry.promoted_appointment = promoted_appointment
        entry.promoted_at = timezone.now()
        entry.save(
            update_fields=[
                "status",
                "promoted_appointment",
                "promoted_at",
                "updated_at",
            ]
        )
        return promoted_appointment

    return None


def _build_appointment_reference(slot, queue_token):
    return (
        f"MS-{slot.slot_date:%Y%m%d}-"
        f"D{slot.doctor_profile_id:04d}-Q{queue_token:03d}"
    )
