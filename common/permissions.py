from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied

from team.models import TeamMember


ROLE_OWNER = "owner"
ROLE_ADMIN = "admin"
ROLE_SALESPERSON = "salesperson"

_TEAM_ROLE_MAP = {
    TeamMember.Role.OWNER: ROLE_OWNER,
    TeamMember.Role.ADMIN: ROLE_ADMIN,
    TeamMember.Role.SALESPERSON: ROLE_SALESPERSON,
}


def get_user_role(user):
    """Return the effective role for a user, or None when access is not allowed."""
    if not user.is_authenticated:
        return None

    member = TeamMember.objects.filter(user=user).first()
    if member is not None:
        if not member.is_active:
            return None
        return _TEAM_ROLE_MAP.get(member.role, ROLE_SALESPERSON)

    if user.is_superuser:
        return ROLE_OWNER
    if user.is_staff:
        return ROLE_ADMIN
    return ROLE_SALESPERSON


def role_required(*roles):
    allowed = set(roles)

    def decorator(view):
        @login_required
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            if get_user_role(request.user) not in allowed:
                raise PermissionDenied("You do not have permission to access this page.")
            return view(request, *args, **kwargs)

        return wrapper

    return decorator


def full_access_required(view):
    return role_required(ROLE_OWNER, ROLE_ADMIN)(view)


def member_required(view):
    return role_required(ROLE_OWNER, ROLE_ADMIN, ROLE_SALESPERSON)(view)