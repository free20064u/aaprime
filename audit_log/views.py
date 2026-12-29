from django.shortcuts import render

from common.context import page_context
from common.pagination import paginate
from common.permissions import full_access_required
from team.models import TeamMember
from .models import AuditEvent


@full_access_required
def audit(request):
    """Display audit log of shop activities."""
    event_page = paginate(request, AuditEvent.objects.select_related("actor"))
    context = page_context('audit')
    context.update({
        "team": TeamMember.objects.all(),
        "audit_events": event_page,
        "page_obj": event_page,
        "event_count": AuditEvent.objects.count(),
        "user_action_count": AuditEvent.objects.filter(category__in=(
            AuditEvent.Category.LOGIN,
            AuditEvent.Category.USER,
        )).count(),
        "stock_adjustment_count": AuditEvent.objects.filter(category=AuditEvent.Category.INVENTORY).count(),
        "sales_activity_count": AuditEvent.objects.filter(category=AuditEvent.Category.SALE).count(),
    })
    return render(request, 'audit_log/audit.html', context)
