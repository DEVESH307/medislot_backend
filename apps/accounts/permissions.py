from rest_framework.permissions import BasePermission, SAFE_METHODS


def is_admin_user(user):
    return bool(
        user
        and user.is_authenticated
        and (
            user.is_staff
            or user.is_superuser
            or getattr(user, "role", None) == "ADMIN"
        )
    )


class IsAdminRole(BasePermission):
    def has_permission(self, request, view):
        return is_admin_user(request.user)


class IsAdminOrReadOnly(BasePermission):
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return bool(request.user and request.user.is_authenticated)
        return is_admin_user(request.user)


class IsAdminOrDoctorProfileOwner(BasePermission):
    def has_object_permission(self, request, view, obj):
        if is_admin_user(request.user):
            return True
        return bool(
            request.user
            and request.user.is_authenticated
            and getattr(obj, "user_id", None) == request.user.id
        )
