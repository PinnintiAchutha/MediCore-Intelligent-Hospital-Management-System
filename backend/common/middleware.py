"""Security headers and request audit trail middleware."""
from __future__ import annotations

import logging
import uuid

logger = logging.getLogger("medicore.request")


class SecurityHeadersMiddleware:
    """Attach defensive HTTP security headers to every response."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.request_id = request_id
        response = self.get_response(request)
        response["X-Request-ID"] = request_id
        response["X-Content-Type-Options"] = "nosniff"
        response["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        return response


class RequestAuditMiddleware:
    """Record mutating API requests in the AuditLog table without failing the request."""

    MUTATING_METHODS = {"POST", "PUT", "PATCH", "DELETE"}

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if request.method in self.MUTATING_METHODS and request.path.startswith("/api/"):
            try:
                from apps.audit.models import AuditLog

                user = getattr(request, "user", None)
                actor = user if (user and user.is_authenticated) else None
                hospital_id = getattr(actor, "hospital_id", None) if actor else None
                ip = request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[0].strip() or request.META.get(
                    "REMOTE_ADDR", ""
                )
                AuditLog.objects.create(
                    hospital_id=hospital_id,
                    actor=actor,
                    action=f"API_{request.method}",
                    resource_type=request.path.split("/")[3] if len(request.path.split("/")) > 3 else "api",
                    resource_id="",
                    method=request.method,
                    path=request.path[:255],
                    status_code=response.status_code,
                    ip_address=ip[:45] if ip else None,
                    user_agent=request.META.get("HTTP_USER_AGENT", "")[:255],
                )
            except Exception as exc:
                logger.debug("Audit middleware skipped logging: %s", exc)
        return response
