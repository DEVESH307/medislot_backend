from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.appointments.views import (
    AppointmentSlotViewSet,
    AppointmentViewSet,
    DoctorScheduleViewSet,
    WaitlistViewSet,
)

router = DefaultRouter()
router.register("schedules", DoctorScheduleViewSet, basename="schedule")
router.register("slots", AppointmentSlotViewSet, basename="slot")
router.register("bookings", AppointmentViewSet, basename="booking")
router.register("waitlist", WaitlistViewSet, basename="waitlist")

urlpatterns = [
    path("", include(router.urls)),
]
