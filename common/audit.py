from django.utils import timezone

from audit_log.models import AuditEvent


def record_event(request, *, title, detail, category, icon, tone):
    AuditEvent.objects.create(
        actor=request.user if request.user.is_authenticated else None,
        title=title,
        detail=detail,
        category=category,
        icon=icon,
        tone=tone,
        created_at=timezone.now(),
    )
