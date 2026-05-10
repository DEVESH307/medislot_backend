from datetime import date, datetime

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from apps.doctors.models import DoctorProfile


class DoctorSchedule(models.Model):
    class Weekday(models.IntegerChoices):
        MONDAY = 0, "Monday"
        TUESDAY = 1, "Tuesday"
        WEDNESDAY = 2, "Wednesday"
        THURSDAY = 3, "Thursday"
        FRIDAY = 4, "Friday"
        SATURDAY = 5, "Saturday"
        SUNDAY = 6, "Sunday"

    doctor_profile = models.ForeignKey(
        DoctorProfile,
        on_delete=models.CASCADE,
        related_name="schedules",
    )
    weekday = models.PositiveSmallIntegerField(choices=Weekday.choices)
    start_time = models.TimeField()
    end_time = models.TimeField()
    slot_duration_minutes = models.PositiveSmallIntegerField(
        default=15,
        validators=[MinValueValidator(5), MaxValueValidator(180)],
    )
    buffer_minutes = models.PositiveSmallIntegerField(
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(60)],
    )
    valid_from = models.DateField()
    valid_to = models.DateField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["doctor_profile_id", "weekday", "start_time"]
        constraints = [
            models.UniqueConstraint(
                fields=["doctor_profile", "weekday", "start_time", "end_time", "valid_from"],
                name="unique_doctor_schedule_window",
            )
        ]
        indexes = [
            models.Index(fields=["doctor_profile", "weekday", "is_active"]),
            models.Index(fields=["valid_from", "valid_to"]),
        ]

    def clean(self):
        if self.end_time <= self.start_time:
            raise ValidationError({"end_time": "End time must be after start time."})
        if self.valid_to and self.valid_to < self.valid_from:
            raise ValidationError({"valid_to": "Valid-to date cannot be before valid-from date."})

        start_at = datetime.combine(date.min, self.start_time)
        end_at = datetime.combine(date.min, self.end_time)
        total_minutes = int((end_at - start_at).total_seconds() // 60)
        if self.slot_duration_minutes > total_minutes:
            raise ValidationError(
                {"slot_duration_minutes": "Slot duration must fit within the schedule window."}
            )

    def __str__(self):
        return (
            f"{self.doctor_profile} - {self.get_weekday_display()} "
            f"{self.start_time}-{self.end_time}"
        )


class AppointmentSlot(models.Model):
    class Status(models.TextChoices):
        AVAILABLE = "AVAILABLE", "Available"
        BOOKED = "BOOKED", "Booked"
        BLOCKED = "BLOCKED", "Blocked"

    doctor_profile = models.ForeignKey(
        DoctorProfile,
        on_delete=models.CASCADE,
        related_name="appointment_slots",
    )
    schedule = models.ForeignKey(
        DoctorSchedule,
        on_delete=models.SET_NULL,
        related_name="appointment_slots",
        blank=True,
        null=True,
    )
    slot_date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.AVAILABLE,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["slot_date", "start_time", "doctor_profile_id"]
        constraints = [
            models.UniqueConstraint(
                fields=["doctor_profile", "slot_date", "start_time", "end_time"],
                name="unique_doctor_slot_time",
            )
        ]
        indexes = [
            models.Index(fields=["doctor_profile", "slot_date", "status"]),
            models.Index(fields=["slot_date", "status"]),
        ]

    def clean(self):
        if self.end_time <= self.start_time:
            raise ValidationError({"end_time": "End time must be after start time."})

    def __str__(self):
        return (
            f"{self.doctor_profile} - {self.slot_date} "
            f"{self.start_time}-{self.end_time} ({self.status})"
        )


class AppointmentQueueCounter(models.Model):
    doctor_profile = models.ForeignKey(
        DoctorProfile,
        on_delete=models.CASCADE,
        related_name="queue_counters",
    )
    appointment_date = models.DateField()
    last_token = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["doctor_profile_id", "appointment_date"]
        constraints = [
            models.UniqueConstraint(
                fields=["doctor_profile", "appointment_date"],
                name="unique_queue_counter_per_doctor_day",
            )
        ]
        indexes = [
            models.Index(fields=["doctor_profile", "appointment_date"]),
        ]

    def __str__(self):
        return (
            f"{self.doctor_profile} - {self.appointment_date} "
            f"last token {self.last_token}"
        )


class Appointment(models.Model):
    class Status(models.TextChoices):
        SCHEDULED = "SCHEDULED", "Scheduled"
        CANCELLED = "CANCELLED", "Cancelled"
        COMPLETED = "COMPLETED", "Completed"
        NO_SHOW = "NO_SHOW", "No show"

    appointment_reference = models.CharField(max_length=40, unique=True)
    patient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="patient_appointments",
    )
    doctor_profile = models.ForeignKey(
        DoctorProfile,
        on_delete=models.PROTECT,
        related_name="appointments",
    )
    slot = models.ForeignKey(
        AppointmentSlot,
        on_delete=models.PROTECT,
        related_name="appointments",
    )
    appointment_date = models.DateField()
    queue_token = models.PositiveIntegerField()
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.SCHEDULED,
    )
    symptoms = models.TextField(blank=True)
    cancellation_reason = models.TextField(blank=True)
    booked_at = models.DateTimeField(auto_now_add=True)
    cancelled_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-appointment_date", "slot__start_time", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["doctor_profile", "appointment_date", "queue_token"],
                name="unique_queue_token_per_doctor_day",
            )
        ]
        indexes = [
            models.Index(fields=["patient", "status"]),
            models.Index(fields=["doctor_profile", "appointment_date", "status"]),
            models.Index(fields=["appointment_date", "queue_token"]),
        ]

    def __str__(self):
        return f"{self.appointment_reference} - token {self.queue_token}"


class WaitlistEntry(models.Model):
    class Status(models.TextChoices):
        WAITING = "WAITING", "Waiting"
        PROMOTED = "PROMOTED", "Promoted"
        CANCELLED = "CANCELLED", "Cancelled"
        EXPIRED = "EXPIRED", "Expired"

    patient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="waitlist_entries",
    )
    doctor_profile = models.ForeignKey(
        DoctorProfile,
        on_delete=models.PROTECT,
        related_name="waitlist_entries",
    )
    slot = models.ForeignKey(
        AppointmentSlot,
        on_delete=models.CASCADE,
        related_name="waitlist_entries",
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.WAITING,
    )
    symptoms = models.TextField(blank=True)
    promoted_appointment = models.ForeignKey(
        Appointment,
        on_delete=models.SET_NULL,
        related_name="source_waitlist_entries",
        blank=True,
        null=True,
    )
    joined_at = models.DateTimeField(auto_now_add=True)
    promoted_at = models.DateTimeField(blank=True, null=True)
    cancelled_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["slot_id", "joined_at", "id"]
        indexes = [
            models.Index(fields=["slot", "status"]),
            models.Index(fields=["patient", "status"]),
            models.Index(fields=["doctor_profile", "status"]),
        ]

    def __str__(self):
        return f"{self.patient} waiting for slot {self.slot_id} ({self.status})"
