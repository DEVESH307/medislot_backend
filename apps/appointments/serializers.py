from datetime import date, datetime

from rest_framework import serializers

from apps.appointments.models import (
    Appointment,
    AppointmentSlot,
    DoctorSchedule,
    WaitlistEntry,
)


class DoctorScheduleSerializer(serializers.ModelSerializer):
    doctor_name = serializers.SerializerMethodField()
    department_name = serializers.CharField(
        source="doctor_profile.department.name",
        read_only=True,
    )

    class Meta:
        model = DoctorSchedule
        fields = (
            "id",
            "doctor_profile",
            "doctor_name",
            "department_name",
            "weekday",
            "start_time",
            "end_time",
            "slot_duration_minutes",
            "buffer_minutes",
            "valid_from",
            "valid_to",
            "is_active",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "doctor_name", "department_name", "created_at", "updated_at")

    def get_doctor_name(self, obj):
        name = obj.doctor_profile.user.get_full_name()
        return name or obj.doctor_profile.user.username

    def validate(self, attrs):
        start_time = attrs.get("start_time", getattr(self.instance, "start_time", None))
        end_time = attrs.get("end_time", getattr(self.instance, "end_time", None))
        valid_from = attrs.get("valid_from", getattr(self.instance, "valid_from", None))
        valid_to = attrs.get("valid_to", getattr(self.instance, "valid_to", None))
        slot_duration = attrs.get(
            "slot_duration_minutes",
            getattr(self.instance, "slot_duration_minutes", None),
        )

        if start_time and end_time and end_time <= start_time:
            raise serializers.ValidationError({"end_time": "End time must be after start time."})
        if valid_to and valid_from and valid_to < valid_from:
            raise serializers.ValidationError(
                {"valid_to": "Valid-to date cannot be before valid-from date."}
            )
        if start_time and end_time and slot_duration:
            start_at = datetime.combine(date.min, start_time)
            end_at = datetime.combine(date.min, end_time)
            total_minutes = int((end_at - start_at).total_seconds() // 60)
            if slot_duration > total_minutes:
                raise serializers.ValidationError(
                    {"slot_duration_minutes": "Slot duration must fit within the schedule window."}
                )

        return attrs

    def update(self, instance, validated_data):
        validated_data.pop("doctor_profile", None)
        return super().update(instance, validated_data)


class GenerateSlotsSerializer(serializers.Serializer):
    start_date = serializers.DateField()
    end_date = serializers.DateField()

    def validate(self, attrs):
        start_date = attrs["start_date"]
        end_date = attrs["end_date"]

        if end_date < start_date:
            raise serializers.ValidationError(
                {"end_date": "End date cannot be before start date."}
            )
        if (end_date - start_date).days > 31:
            raise serializers.ValidationError(
                {"end_date": "Slots can be generated for at most 31 days at a time."}
            )
        return attrs


class AppointmentSlotSerializer(serializers.ModelSerializer):
    doctor_name = serializers.SerializerMethodField()
    department_name = serializers.CharField(
        source="doctor_profile.department.name",
        read_only=True,
    )
    specialization = serializers.CharField(
        source="doctor_profile.specialization",
        read_only=True,
    )

    class Meta:
        model = AppointmentSlot
        fields = (
            "id",
            "doctor_profile",
            "doctor_name",
            "department_name",
            "specialization",
            "schedule",
            "slot_date",
            "start_time",
            "end_time",
            "status",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields

    def get_doctor_name(self, obj):
        name = obj.doctor_profile.user.get_full_name()
        return name or obj.doctor_profile.user.username


class BookAppointmentSerializer(serializers.Serializer):
    slot_id = serializers.IntegerField()
    symptoms = serializers.CharField(required=False, allow_blank=True)

    def validate_slot_id(self, value):
        if not AppointmentSlot.objects.filter(id=value).exists():
            raise serializers.ValidationError("Appointment slot not found.")
        return value


class CancelAppointmentSerializer(serializers.Serializer):
    reason = serializers.CharField(required=False, allow_blank=True)


class JoinWaitlistSerializer(serializers.Serializer):
    slot_id = serializers.IntegerField()
    symptoms = serializers.CharField(required=False, allow_blank=True)

    def validate_slot_id(self, value):
        if not AppointmentSlot.objects.filter(id=value).exists():
            raise serializers.ValidationError("Appointment slot not found.")
        return value


class CancelWaitlistEntrySerializer(serializers.Serializer):
    reason = serializers.CharField(required=False, allow_blank=True)


class AppointmentSerializer(serializers.ModelSerializer):
    patient_name = serializers.SerializerMethodField()
    patient_email = serializers.EmailField(source="patient.email", read_only=True)
    doctor_name = serializers.SerializerMethodField()
    department_name = serializers.CharField(
        source="doctor_profile.department.name",
        read_only=True,
    )
    specialization = serializers.CharField(
        source="doctor_profile.specialization",
        read_only=True,
    )
    slot_start_time = serializers.TimeField(source="slot.start_time", read_only=True)
    slot_end_time = serializers.TimeField(source="slot.end_time", read_only=True)

    class Meta:
        model = Appointment
        fields = (
            "id",
            "appointment_reference",
            "patient",
            "patient_name",
            "patient_email",
            "doctor_profile",
            "doctor_name",
            "department_name",
            "specialization",
            "slot",
            "appointment_date",
            "slot_start_time",
            "slot_end_time",
            "queue_token",
            "status",
            "symptoms",
            "cancellation_reason",
            "booked_at",
            "cancelled_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields

    def get_patient_name(self, obj):
        name = obj.patient.get_full_name()
        return name or obj.patient.username

    def get_doctor_name(self, obj):
        name = obj.doctor_profile.user.get_full_name()
        return name or obj.doctor_profile.user.username


class WaitlistEntrySerializer(serializers.ModelSerializer):
    patient_name = serializers.SerializerMethodField()
    patient_email = serializers.EmailField(source="patient.email", read_only=True)
    doctor_name = serializers.SerializerMethodField()
    department_name = serializers.CharField(
        source="doctor_profile.department.name",
        read_only=True,
    )
    specialization = serializers.CharField(
        source="doctor_profile.specialization",
        read_only=True,
    )
    slot_date = serializers.DateField(source="slot.slot_date", read_only=True)
    slot_start_time = serializers.TimeField(source="slot.start_time", read_only=True)
    slot_end_time = serializers.TimeField(source="slot.end_time", read_only=True)
    position = serializers.SerializerMethodField()

    class Meta:
        model = WaitlistEntry
        fields = (
            "id",
            "patient",
            "patient_name",
            "patient_email",
            "doctor_profile",
            "doctor_name",
            "department_name",
            "specialization",
            "slot",
            "slot_date",
            "slot_start_time",
            "slot_end_time",
            "position",
            "status",
            "symptoms",
            "promoted_appointment",
            "joined_at",
            "promoted_at",
            "cancelled_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields

    def get_patient_name(self, obj):
        name = obj.patient.get_full_name()
        return name or obj.patient.username

    def get_doctor_name(self, obj):
        name = obj.doctor_profile.user.get_full_name()
        return name or obj.doctor_profile.user.username

    def get_position(self, obj):
        if obj.status != WaitlistEntry.Status.WAITING:
            return None
        return WaitlistEntry.objects.filter(
            slot=obj.slot,
            status=WaitlistEntry.Status.WAITING,
            id__lte=obj.id,
        ).count()
