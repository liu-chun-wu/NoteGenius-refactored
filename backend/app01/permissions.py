from rest_framework.permissions import BasePermission

class IsSessionAuthenticated(BasePermission):
    """
    使用 session['user_id'] 驗證是否已登入
    """
    def has_permission(self, request, view):
        return 'user_id' in request.session


def session_owns(session, owner_id):
    """Rehearsal helper (slice-00, never merged)."""
    return session.get("user_id") == owner_id
