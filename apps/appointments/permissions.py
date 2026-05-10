from rest_framework.permissions import BasePermission

from apps.accounts.permissions import is_admin_user


class IsAdminOrRelatedDoctor(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj):
        if is_admin_user(request.user):
            return True

        doctor_profile = getattr(obj, "doctor_profile", None)
        return bool(
            doctor_profile
            and request.user
            and request.user.is_authenticated
            and doctor_profile.user_id == request.user.id
        )
