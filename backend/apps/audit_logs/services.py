from .models import AuditEvent


def get_client_ip(request):
    if not request:
        return None
    xff = request.META.get("HTTP_X_FORWARDED_FOR")
    if xff:
        return xff.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def log_audit_event(
    action,
    actor=None,
    target_type="",
    target_id="",
    request=None,
    metadata=None,
    status="success",
):
    """Record a security or administrative audit event safely without logging secrets."""
    ip_address = get_client_ip(request)
    ua = ""
    if request:
        ua = (request.META.get("HTTP_USER_AGENT") or "")[:300]
    return AuditEvent.objects.create(
        actor=actor if getattr(actor, "is_authenticated", False) else None,
        action=action,
        target_type=target_type,
        target_id=str(target_id) if target_id else "",
        ip_address=ip_address,
        user_agent=ua,
        metadata=metadata or {},
        status=status,
    )
