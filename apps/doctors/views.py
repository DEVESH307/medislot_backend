from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.accounts.permissions import IsAdminOrDoctorProfileOwner, IsAdminOrReadOnly
from apps.doctors.models import Department, DoctorProfile
from apps.doctors.serializers import DepartmentSerializer, DoctorProfileSerializer


class DepartmentViewSet(viewsets.ModelViewSet):
    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer
    permission_classes = [IsAdminOrReadOnly]

    def get_queryset(self):
        queryset = super().get_queryset()
        is_active = self.request.query_params.get("is_active")
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == "true")
        return queryset


class DoctorProfileViewSet(viewsets.ModelViewSet):
    serializer_class = DoctorProfileSerializer

    def get_queryset(self):
        queryset = (
            DoctorProfile.objects.select_related("user", "department")
            .filter(department__is_active=True)
            .order_by("user__first_name", "user__last_name", "id")
        )

        department_id = self.request.query_params.get("department_id")
        specialization = self.request.query_params.get("specialization")
        accepting = self.request.query_params.get("accepting")
        max_fee = self.request.query_params.get("max_fee")

        if department_id:
            queryset = queryset.filter(department_id=department_id)
        if specialization:
            queryset = queryset.filter(specialization__icontains=specialization)
        if accepting is not None:
            queryset = queryset.filter(is_accepting_appointments=accepting.lower() == "true")
        if max_fee:
            queryset = queryset.filter(consultation_fee__lte=max_fee)

        return queryset

    def get_permissions(self):
        if self.action in {"list", "retrieve"}:
            return [IsAuthenticated()]
        if self.action == "me":
            return [IsAuthenticated()]
        if self.action in {"update", "partial_update"}:
            return [IsAdminOrDoctorProfileOwner()]
        return [IsAdminOrReadOnly()]

    @action(detail=False, methods=["get", "patch"], url_path="me")
    def me(self, request):
        try:
            profile = request.user.doctor_profile
        except DoctorProfile.DoesNotExist:
            return Response(
                {"detail": "Doctor profile not found for this user."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if request.method == "GET":
            return Response(self.get_serializer(profile).data)

        serializer = self.get_serializer(profile, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)
