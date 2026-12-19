from django.conf import settings


def site_info(request):
    return {
        "SITE_NAME": settings.SITE_NAME,
        "SITE_OWNER": settings.SITE_OWNER,
    }


def client_nav(request):
    if not request.user.is_authenticated:
        return {}
    clients = list(request.user.clients.all())
    match = getattr(request, "resolver_match", None)
    current_id = match.kwargs.get("client_id") if match else None
    current = next((c for c in clients if c.pk == current_id), None)
    return {"nav_clients": clients, "current_client": current}
