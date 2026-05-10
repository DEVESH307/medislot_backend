from django.contrib import admin

from apps.doctors.models import Department, DoctorProfile


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ("name", "is_active", "created_at", "updated_at")
    list_filter = ("is_active",)
    search_fields = ("name",)


@admin.register(DoctorProfile)
class DoctorProfileAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "department",
        "specialization",
        "license_number",
        "consultation_fee",
        "is_accepting_appointments",
    )
    list_filter = ("department", "is_accepting_appointments")
    search_fields = (
        "user__username",
        "user__email",
        "user__first_name",
        "user__last_name",
        "specialization",
        "license_number",
    )
    autocomplete_fields = ("user", "department")
