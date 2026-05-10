from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.doctors.views import DepartmentViewSet, DoctorProfileViewSet

router = DefaultRouter()
router.register("departments", DepartmentViewSet, basename="department")
router.register("", DoctorProfileViewSet, basename="doctor")

urlpatterns = [
    path("", include(router.urls)),
]
