from django.db.models import Count, Q
from rest_framework.exceptions import PermissionDenied

from apps.accounts.permissions import is_admin_user
from apps.appointments.models import Appointment, AppointmentSlot, WaitlistEntry
from apps.doctors.models import DoctorProfile


def get_allowed_doctor_ids(user, requested_doctor_id=None):
    if is_admin_user(user):
        if requested_doctor_id:
            return [requested_doctor_id]
        return list(DoctorProfile.objects.values_list("id", flat=True))

    if getattr(user, "role", None) == "DOCTOR":
        try:
            doctor_id = user.doctor_profile.id
        except DoctorProfile.DoesNotExist as exc:
            raise PermissionDenied("Doctor profile not found for this user.") from exc

        if requested_doctor_id and requested_doctor_id != doctor_id:
            raise PermissionDenied("Doctors can view analytics only for their own profile.")
        return [doctor_id]

    raise PermissionDenied("Analytics are available only to admins and doctors.")


def build_summary(start_date, end_date, doctor_ids):
    appointments = _appointment_queryset(start_date, end_date, doctor_ids)
    slots = _slot_queryset(start_date, end_date, doctor_ids)
    waitlist_entries = _waitlist_queryset(start_date, end_date, doctor_ids)

    total_appointments = appointments.count()
    cancelled_appointments = appointments.filter(status=Appointment.Status.CANCELLED).count()
    total_slots = slots.count()
    booked_slots = slots.filter(status=AppointmentSlot.Status.BOOKED).count()
    promoted_waitlist = waitlist_entries.filter(status=WaitlistEntry.Status.PROMOTED).count()
    total_waitlist = waitlist_entries.count()

    return {
        "start_date": start_date,
        "end_date": end_date,
        "total_appointments": total_appointments,
        "scheduled_appointments": appointments.filter(
            status=Appointment.Status.SCHEDULED
        ).count(),
        "completed_appointments": appointments.filter(
            status=Appointment.Status.COMPLETED
        ).count(),
        "cancelled_appointments": cancelled_appointments,
        "no_show_appointments": appointments.filter(status=Appointment.Status.NO_SHOW).count(),
        "total_slots": total_slots,
        "available_slots": slots.filter(status=AppointmentSlot.Status.AVAILABLE).count(),
        "booked_slots": booked_slots,
        "blocked_slots": slots.filter(status=AppointmentSlot.Status.BLOCKED).count(),
        "slot_utilization_percentage": _percentage(booked_slots, total_slots),
        "cancellation_rate_percentage": _percentage(
            cancelled_appointments,
            total_appointments,
        ),
        "total_waitlist_entries": total_waitlist,
        "waiting_waitlist_entries": waitlist_entries.filter(
            status=WaitlistEntry.Status.WAITING
        ).count(),
        "promoted_waitlist_entries": promoted_waitlist,
        "waitlist_promotion_rate_percentage": _percentage(
            promoted_waitlist,
            total_waitlist,
        ),
    }


def build_daily_bookings(start_date, end_date, doctor_ids):
    rows = (
        _appointment_queryset(start_date, end_date, doctor_ids)
        .values("appointment_date")
        .annotate(
            total=Count("id"),
            scheduled=Count("id", filter=Q(status=Appointment.Status.SCHEDULED)),
            completed=Count("id", filter=Q(status=Appointment.Status.COMPLETED)),
            cancelled=Count("id", filter=Q(status=Appointment.Status.CANCELLED)),
            no_show=Count("id", filter=Q(status=Appointment.Status.NO_SHOW)),
        )
        .order_by("appointment_date")
    )

    return [
        {
            "date": row["appointment_date"],
            "total": row["total"],
            "scheduled": row["scheduled"],
            "completed": row["completed"],
            "cancelled": row["cancelled"],
            "no_show": row["no_show"],
        }
        for row in rows
    ]


def build_doctor_utilization(start_date, end_date, doctor_ids):
    doctors = DoctorProfile.objects.select_related("user", "department").filter(id__in=doctor_ids)
    output = []

    for doctor in doctors:
        slots = _slot_queryset(start_date, end_date, [doctor.id])
        appointments = _appointment_queryset(start_date, end_date, [doctor.id])
        waitlist_entries = _waitlist_queryset(start_date, end_date, [doctor.id])

        total_slots = slots.count()
        booked_slots = slots.filter(status=AppointmentSlot.Status.BOOKED).count()
        total_appointments = appointments.count()
        cancelled_appointments = appointments.filter(
            status=Appointment.Status.CANCELLED
        ).count()
        promoted_waitlist = waitlist_entries.filter(
            status=WaitlistEntry.Status.PROMOTED
        ).count()

        output.append(
            {
                "doctor_profile_id": doctor.id,
                "doctor_name": doctor.user.get_full_name() or doctor.user.username,
                "department": doctor.department.name,
                "specialization": doctor.specialization,
                "total_slots": total_slots,
                "booked_slots": booked_slots,
                "available_slots": slots.filter(
                    status=AppointmentSlot.Status.AVAILABLE
                ).count(),
                "blocked_slots": slots.filter(status=AppointmentSlot.Status.BLOCKED).count(),
                "slot_utilization_percentage": _percentage(booked_slots, total_slots),
                "total_appointments": total_appointments,
                "cancelled_appointments": cancelled_appointments,
                "cancellation_rate_percentage": _percentage(
                    cancelled_appointments,
                    total_appointments,
                ),
                "waitlist_promotions": promoted_waitlist,
            }
        )

    return output


def build_waitlist_metrics(start_date, end_date, doctor_ids):
    rows = (
        _waitlist_queryset(start_date, end_date, doctor_ids)
        .values("slot__slot_date")
        .annotate(
            total=Count("id"),
            waiting=Count("id", filter=Q(status=WaitlistEntry.Status.WAITING)),
            promoted=Count("id", filter=Q(status=WaitlistEntry.Status.PROMOTED)),
            cancelled=Count("id", filter=Q(status=WaitlistEntry.Status.CANCELLED)),
            expired=Count("id", filter=Q(status=WaitlistEntry.Status.EXPIRED)),
        )
        .order_by("slot__slot_date")
    )

    return [
        {
            "date": row["slot__slot_date"],
            "total": row["total"],
            "waiting": row["waiting"],
            "promoted": row["promoted"],
            "cancelled": row["cancelled"],
            "expired": row["expired"],
            "promotion_rate_percentage": _percentage(row["promoted"], row["total"]),
        }
        for row in rows
    ]


def _appointment_queryset(start_date, end_date, doctor_ids):
    return Appointment.objects.filter(
        appointment_date__gte=start_date,
        appointment_date__lte=end_date,
        doctor_profile_id__in=doctor_ids,
    )


def _slot_queryset(start_date, end_date, doctor_ids):
    return AppointmentSlot.objects.filter(
        slot_date__gte=start_date,
        slot_date__lte=end_date,
        doctor_profile_id__in=doctor_ids,
    )


def _waitlist_queryset(start_date, end_date, doctor_ids):
    return WaitlistEntry.objects.filter(
        slot__slot_date__gte=start_date,
        slot__slot_date__lte=end_date,
        doctor_profile_id__in=doctor_ids,
    )


def _percentage(numerator, denominator):
    if denominator == 0:
        return 0.0
    return round((numerator / denominator) * 100, 2)
