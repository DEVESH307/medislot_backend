from django.contrib.auth import get_user_model
from rest_framework import serializers

from apps.doctors.models import Department, DoctorProfile

User = get_user_model()


class DepartmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Department
        fields = (
            "id",
            "name",
            "description",
            "is_active",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_at", "updated_at")

    def validate_name(self, value):
        return value.strip()


class DoctorUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "username", "email", "first_name", "last_name", "phone_number")


class DoctorProfileSerializer(serializers.ModelSerializer):
    user_details = DoctorUserSerializer(source="user", read_only=True)
    department_details = DepartmentSerializer(source="department", read_only=True)

    class Meta:
        model = DoctorProfile
        fields = (
            "id",
            "user",
            "user_details",
            "department",
            "department_details",
            "specialization",
            "license_number",
            "qualification",
            "experience_years",
            "consultation_fee",
            "average_consultation_minutes",
            "bio",
            "is_accepting_appointments",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "user_details", "department_details", "created_at", "updated_at")

    def validate_user(self, user):
        if DoctorProfile.objects.filter(user=user).exists():
            raise serializers.ValidationError("This user already has a doctor profile.")
        return user

    def validate_department(self, department):
        if not department.is_active:
            raise serializers.ValidationError("Doctor cannot be assigned to an inactive department.")
        return department

    def create(self, validated_data):
        user = validated_data["user"]
        if user.role != User.Role.DOCTOR:
            user.role = User.Role.DOCTOR
            user.save(update_fields=["role"])
        return super().create(validated_data)

    def update(self, instance, validated_data):
        validated_data.pop("user", None)
        return super().update(instance, validated_data)
