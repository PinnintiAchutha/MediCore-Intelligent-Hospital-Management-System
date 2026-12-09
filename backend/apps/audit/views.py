from common.permissions import ADMIN_ROLES, ROLE_SUPER_ADMIN, RoleBasedPermission
from django.db.models import Count
from django.utils import timezone
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.audit.models import AuditLog, SecurityAlert
from apps.audit.serializers import AuditLogSerializer, SecurityAlertSerializer
from apps.audit.services import compute_security_posture


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    """Read-only audit log explorer for Hospital Admins and Super Admins."""

    queryset = AuditLog.objects.select_related("actor", "hospital").all()
    serializer_class = AuditLogSerializer
    permission_classes = [RoleBasedPermission]
    allowed_roles = ADMIN_ROLES
    read_roles = ADMIN_ROLES
    search_fields = ["action", "resource_type", "path", "actor__email"]
    filterset_fields = ["action", "resource_type", "status_code", "hospital"]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.is_superuser or user.role == ROLE_SUPER_ADMIN:
            return qs
        return qs.filter(hospital_id=user.hospital_id)


class SecurityAlertViewSet(viewsets.ModelViewSet):
    """Security monitoring feed with alert resolution and threat summary."""

    queryset = SecurityAlert.objects.select_related("user", "hospital").all()
    serializer_class = SecurityAlertSerializer
    permission_classes = [RoleBasedPermission]
    allowed_roles = ADMIN_ROLES
    read_roles = ADMIN_ROLES
    search_fields = ["alert_type", "description", "source_ip"]
    filterset_fields = ["severity", "is_resolved", "alert_type", "hospital"]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.is_superuser or user.role == ROLE_SUPER_ADMIN:
            return qs
        return qs.filter(hospital_id=user.hospital_id)

    @action(detail=True, methods=["post"])
    def resolve(self, request, pk=None):
        alert = self.get_object()
        alert.is_resolved = True
        alert.resolved_by = request.user
        alert.resolved_at = timezone.now()
        alert.save(update_fields=["is_resolved", "resolved_by", "resolved_at"])
        return Response(SecurityAlertSerializer(alert).data)

    @action(detail=False, methods=["get"])
    def summary(self, request):
        qs = self.get_queryset()
        by_severity = dict(qs.values_list("severity").annotate(total=Count("id")))
        return Response(
            {
                "total_alerts": qs.count(),
                "unresolved_alerts": qs.filter(is_resolved=False).count(),
                "by_severity": by_severity,
                "recent_failed_logins": AuditLog.objects.filter(action="AUTH_LOGIN_FAILED").count(),
            }
        )

    @action(detail=False, methods=["get"])
    def posture(self, request):
        """Return live security posture score and grade."""
        user = request.user
        hospital_id = None if (user.is_superuser or user.role == ROLE_SUPER_ADMIN) else (
            str(user.hospital_id) if user.hospital_id else None
        )
        return Response(compute_security_posture(hospital_id=hospital_id))
