from django.contrib import admin

from apps.appointments.models import (
    Appointment,
    AppointmentQueueCounter,
    AppointmentSlot,
    DoctorSchedule,
    WaitlistEntry,
)


@admin.register(DoctorSchedule)
class DoctorScheduleAdmin(admin.ModelAdmin):
    list_display = (
        "doctor_profile",
        "weekday",
        "start_time",
        "end_time",
        "slot_duration_minutes",
        "valid_from",
        "valid_to",
        "is_active",
    )
    list_filter = ("weekday", "is_active", "doctor_profile__department")
    search_fields = (
        "doctor_profile__user__username",
        "doctor_profile__user__email",
        "doctor_profile__specialization",
    )
    autocomplete_fields = ("doctor_profile",)


@admin.register(AppointmentSlot)
class AppointmentSlotAdmin(admin.ModelAdmin):
    list_display = (
        "doctor_profile",
        "slot_date",
        "start_time",
        "end_time",
        "status",
    )
    list_filter = ("slot_date", "status", "doctor_profile__department")
    search_fields = (
        "doctor_profile__user__username",
        "doctor_profile__user__email",
        "doctor_profile__specialization",
    )
    autocomplete_fields = ("doctor_profile", "schedule")


@admin.register(AppointmentQueueCounter)
class AppointmentQueueCounterAdmin(admin.ModelAdmin):
    list_display = ("doctor_profile", "appointment_date", "last_token")
    list_filter = ("appointment_date", "doctor_profile__department")
    search_fields = (
        "doctor_profile__user__username",
        "doctor_profile__user__email",
        "doctor_profile__specialization",
    )
    autocomplete_fields = ("doctor_profile",)


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = (
        "appointment_reference",
        "patient",
        "doctor_profile",
        "appointment_date",
        "queue_token",
        "status",
    )
    list_filter = ("appointment_date", "status", "doctor_profile__department")
    search_fields = (
        "appointment_reference",
        "patient__username",
        "patient__email",
        "doctor_profile__user__username",
        "doctor_profile__user__email",
    )
    autocomplete_fields = ("patient", "doctor_profile", "slot")


@admin.register(WaitlistEntry)
class WaitlistEntryAdmin(admin.ModelAdmin):
    list_display = (
        "patient",
        "doctor_profile",
        "slot",
        "status",
        "promoted_appointment",
        "joined_at",
    )
    list_filter = ("status", "slot__slot_date", "doctor_profile__department")
    search_fields = (
        "patient__username",
        "patient__email",
        "doctor_profile__user__username",
        "doctor_profile__user__email",
    )
    autocomplete_fields = ("patient", "doctor_profile", "slot", "promoted_appointment")
