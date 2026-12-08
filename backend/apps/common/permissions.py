from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsStudent(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == "student")


class IsTeacher(BasePermission):
    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role in ("teacher", "institution_admin", "super_admin")
        )


class IsInstitutionAdmin(BasePermission):
    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role in ("institution_admin", "super_admin")
        )


class IsSuperAdmin(BasePermission):
    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and (request.user.role == "super_admin" or request.user.is_superuser)
        )


class IsOwnerOrReadOnly(BasePermission):
    """Object-level permission to only allow owners of an object to edit or delete it."""

    owner_field = "owner"

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        owner = getattr(obj, self.owner_field, None) or getattr(obj, "user", None)
        return owner == request.user or request.user.role == "super_admin"


class IsOwner(BasePermission):
    """Strict object-level permission: only the owner (or super_admin when explicitly allowed) can access."""

    owner_field = "owner"

    def has_object_permission(self, request, view, obj):
        owner = getattr(obj, self.owner_field, None)
        if owner is None:
            owner = getattr(obj, "user", None)
        if owner is None:
            owner = getattr(obj, "student", None)
        return owner == request.user
