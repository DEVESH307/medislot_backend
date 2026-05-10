from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.accounts.permissions import is_admin_user
from apps.appointments.models import (
    Appointment,
    AppointmentSlot,
    DoctorSchedule,
    WaitlistEntry,
)
from apps.appointments.permissions import IsAdminOrRelatedDoctor
from apps.appointments.serializers import (
    AppointmentSerializer,
    AppointmentSlotSerializer,
    BookAppointmentSerializer,
    CancelAppointmentSerializer,
    CancelWaitlistEntrySerializer,
    DoctorScheduleSerializer,
    GenerateSlotsSerializer,
    JoinWaitlistSerializer,
    WaitlistEntrySerializer,
)
from apps.appointments.services import (
    book_appointment,
    cancel_appointment,
    cancel_waitlist_entry,
    generate_slots_for_schedule,
    join_waitlist,
)


class DoctorScheduleViewSet(viewsets.ModelViewSet):
    serializer_class = DoctorScheduleSerializer

    def get_queryset(self):
        queryset = DoctorSchedule.objects.select_related(
            "doctor_profile",
            "doctor_profile__user",
            "doctor_profile__department",
        )

        doctor_id = self.request.query_params.get("doctor_id")
        weekday = self.request.query_params.get("weekday")
        active = self.request.query_params.get("active")

        if doctor_id:
            queryset = queryset.filter(doctor_profile_id=doctor_id)
        if weekday is not None:
            queryset = queryset.filter(weekday=weekday)
        if active is not None:
            queryset = queryset.filter(is_active=active.lower() == "true")

        return queryset

    def get_permissions(self):
        if self.action in {"update", "partial_update", "destroy", "generate_slots"}:
            return [IsAuthenticated(), IsAdminOrRelatedDoctor()]
        return [IsAuthenticated()]

    def perform_create(self, serializer):
        doctor_profile = serializer.validated_data["doctor_profile"]
        self._ensure_can_manage_doctor_profile(doctor_profile)
        serializer.save()

    def perform_update(self, serializer):
        self._ensure_can_manage_doctor_profile(serializer.instance.doctor_profile)
        serializer.save()

    @action(detail=True, methods=["post"], url_path="generate-slots")
    def generate_slots(self, request, pk=None):
        schedule = self.get_object()
        serializer = GenerateSlotsSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        result = generate_slots_for_schedule(
            schedule=schedule,
            start_date=serializer.validated_data["start_date"],
            end_date=serializer.validated_data["end_date"],
        )

        return Response(
            {
                "message": "Slot generation completed",
                "created_count": result["created_count"],
                "existing_count": result["existing_count"],
                "slot_ids": result["slot_ids"],
            },
            status=status.HTTP_201_CREATED,
        )

    def _ensure_can_manage_doctor_profile(self, doctor_profile):
        if is_admin_user(self.request.user):
            return
        if doctor_profile.user_id == self.request.user.id:
            return
        raise PermissionDenied("You can manage only your own doctor schedule.")


class AppointmentSlotViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = AppointmentSlotSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = AppointmentSlot.objects.select_related(
            "doctor_profile",
            "doctor_profile__user",
            "doctor_profile__department",
            "schedule",
        )

        doctor_id = self.request.query_params.get("doctor_id")
        department_id = self.request.query_params.get("department_id")
        specialization = self.request.query_params.get("specialization")
        slot_date = self.request.query_params.get("date")
        start_date = self.request.query_params.get("start_date")
        end_date = self.request.query_params.get("end_date")
        available = self.request.query_params.get("available")
        status_filter = self.request.query_params.get("status")

        if doctor_id:
            queryset = queryset.filter(doctor_profile_id=doctor_id)
        if department_id:
            queryset = queryset.filter(doctor_profile__department_id=department_id)
        if specialization:
            queryset = queryset.filter(doctor_profile__specialization__icontains=specialization)
        if slot_date:
            queryset = queryset.filter(slot_date=slot_date)
        if start_date:
            queryset = queryset.filter(slot_date__gte=start_date)
        if end_date:
            queryset = queryset.filter(slot_date__lte=end_date)
        if available is not None:
            if available.lower() == "true":
                queryset = queryset.filter(status=AppointmentSlot.Status.AVAILABLE)
            elif available.lower() == "false":
                queryset = queryset.exclude(status=AppointmentSlot.Status.AVAILABLE)
            else:
                raise ValidationError({"available": "Use true or false."})
        if status_filter:
            queryset = queryset.filter(status=status_filter.upper())

        return queryset

    @action(detail=True, methods=["post"])
    def block(self, request, pk=None):
        slot = self.get_object()
        self._ensure_can_manage_slot(slot)

        if slot.status == AppointmentSlot.Status.BOOKED:
            return Response(
                {"detail": "A booked slot cannot be blocked."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        slot.status = AppointmentSlot.Status.BLOCKED
        slot.save(update_fields=["status", "updated_at"])
        return Response(self.get_serializer(slot).data)

    @action(detail=True, methods=["post"])
    def unblock(self, request, pk=None):
        slot = self.get_object()
        self._ensure_can_manage_slot(slot)

        if slot.status == AppointmentSlot.Status.BOOKED:
            return Response(
                {"detail": "A booked slot cannot be unblocked."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        slot.status = AppointmentSlot.Status.AVAILABLE
        slot.save(update_fields=["status", "updated_at"])
        return Response(self.get_serializer(slot).data)

    def _ensure_can_manage_slot(self, slot):
        if is_admin_user(self.request.user):
            return
        if slot.doctor_profile.user_id == self.request.user.id:
            return
        raise PermissionDenied("You can manage only your own appointment slots.")


class AppointmentViewSet(viewsets.GenericViewSet):
    serializer_class = AppointmentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = Appointment.objects.select_related(
            "patient",
            "doctor_profile",
            "doctor_profile__user",
            "doctor_profile__department",
            "slot",
        )

        user = self.request.user
        if is_admin_user(user):
            pass
        elif getattr(user, "role", None) == "DOCTOR":
            queryset = queryset.filter(doctor_profile__user=user)
        else:
            queryset = queryset.filter(patient=user)

        status_filter = self.request.query_params.get("status")
        doctor_id = self.request.query_params.get("doctor_id")
        date = self.request.query_params.get("date")
        start_date = self.request.query_params.get("start_date")
        end_date = self.request.query_params.get("end_date")

        if status_filter:
            queryset = queryset.filter(status=status_filter.upper())
        if doctor_id:
            queryset = queryset.filter(doctor_profile_id=doctor_id)
        if date:
            queryset = queryset.filter(appointment_date=date)
        if start_date:
            queryset = queryset.filter(appointment_date__gte=start_date)
        if end_date:
            queryset = queryset.filter(appointment_date__lte=end_date)

        return queryset

    def list(self, request):
        serializer = self.get_serializer(self.get_queryset(), many=True)
        return Response(serializer.data)

    def retrieve(self, request, pk=None):
        appointment = self.get_object()
        return Response(self.get_serializer(appointment).data)

    def create(self, request):
        serializer = BookAppointmentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        appointment = book_appointment(
            patient=request.user,
            slot_id=serializer.validated_data["slot_id"],
            symptoms=serializer.validated_data.get("symptoms", ""),
        )

        return Response(
            self.get_serializer(appointment).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        appointment = self.get_object()
        serializer = CancelAppointmentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        appointment = cancel_appointment(
            appointment=appointment,
            reason=serializer.validated_data.get("reason", ""),
        )
        return Response(self.get_serializer(appointment).data)


class WaitlistViewSet(viewsets.GenericViewSet):
    serializer_class = WaitlistEntrySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = WaitlistEntry.objects.select_related(
            "patient",
            "doctor_profile",
            "doctor_profile__user",
            "doctor_profile__department",
            "slot",
            "promoted_appointment",
        )

        user = self.request.user
        if is_admin_user(user):
            pass
        elif getattr(user, "role", None) == "DOCTOR":
            queryset = queryset.filter(doctor_profile__user=user)
        else:
            queryset = queryset.filter(patient=user)

        status_filter = self.request.query_params.get("status")
        slot_id = self.request.query_params.get("slot_id")
        doctor_id = self.request.query_params.get("doctor_id")
        date = self.request.query_params.get("date")

        if status_filter:
            queryset = queryset.filter(status=status_filter.upper())
        if slot_id:
            queryset = queryset.filter(slot_id=slot_id)
        if doctor_id:
            queryset = queryset.filter(doctor_profile_id=doctor_id)
        if date:
            queryset = queryset.filter(slot__slot_date=date)

        return queryset

    def list(self, request):
        serializer = self.get_serializer(self.get_queryset(), many=True)
        return Response(serializer.data)

    def retrieve(self, request, pk=None):
        waitlist_entry = self.get_object()
        return Response(self.get_serializer(waitlist_entry).data)

    def create(self, request):
        serializer = JoinWaitlistSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        waitlist_entry = join_waitlist(
            patient=request.user,
            slot_id=serializer.validated_data["slot_id"],
            symptoms=serializer.validated_data.get("symptoms", ""),
        )

        return Response(
            self.get_serializer(waitlist_entry).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        waitlist_entry = self.get_object()
        serializer = CancelWaitlistEntrySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        waitlist_entry = cancel_waitlist_entry(waitlist_entry)
        return Response(self.get_serializer(waitlist_entry).data)
