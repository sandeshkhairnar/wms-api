from rest_framework.permissions import BasePermission, SAFE_METHODS

class IsAdminRole(BasePermission):
    """Allows access only to Admin users."""
    def has_permission(self, request, view):
        return bool(
            request.user and
            request.user.is_authenticated and
            (request.user.role == 'admin' or request.user.is_superuser)
        )

class IsTechnicianOrAdmin(BasePermission):
    """Allows access to Technician and Admin users (stock operations)."""
    def has_permission(self, request, view):
        return bool(
            request.user and
            request.user.is_authenticated and
            request.user.role in ['technician', 'admin']
        )

class IsAuditorOrAdmin(BasePermission):
    """Allows access to Auditor and Admin users (dashboard)."""
    def has_permission(self, request, view):
        return bool(
            request.user and
            request.user.is_authenticated and
            request.user.role in ['auditor', 'admin']
        )
