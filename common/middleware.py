from django.http import HttpResponseForbidden

from common.permissions import ROLE_ADMIN, ROLE_OWNER, get_user_role


class AdminAccessMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path.startswith("/admin/") and request.user.is_authenticated:
            if get_user_role(request.user) not in (ROLE_OWNER, ROLE_ADMIN):
                return HttpResponseForbidden("You do not have permission to access the admin site.")
        return self.get_response(request)