"""ViewSets for Notifications and Notification Templates."""
from __future__ import annotations

from common.mixins import HospitalTenantQuerysetMixin
from common.permissions import (
    ADMIN_ROLES,
    ROLE_ACCOUNTANT,
    ROLE_DOCTOR,
    ROLE_HOSPITAL_ADMIN,
    ROLE_HR_MANAGER,
    ROLE_LAB_TECH,
    ROLE_NURSE,
    ROLE_PHARMACIST,
    ROLE_RECEPTIONIST,
    ROLE_SUPER_ADMIN,
    RoleBasedPermission,
)
from django.utils import timezone
from rest_framework import permissions, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.notifications.models import Notification, NotificationTemplate
from apps.notifications.serializers import (
    NotificationSerializer,
    NotificationTemplateSerializer,
)

STAFF_NOTIFICATION_ROLES = {
    ROLE_SUPER_ADMIN,
    ROLE_HOSPITAL_ADMIN,
    ROLE_DOCTOR,
    ROLE_NURSE,
    ROLE_RECEPTIONIST,
    ROLE_PHARMACIST,
    ROLE_LAB_TECH,
    ROLE_ACCOUNTANT,
    ROLE_HR_MANAGER,
}


class NotificationViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """User notifications feed with mark_read, mark_all_read, and unread_count actions."""

    queryset = Notification.objects.select_related("recipient", "hospital").all()
    serializer_class = NotificationSerializer
    allowed_roles = STAFF_NOTIFICATION_ROLES
    read_roles = None
    search_fields = ["title", "message"]
    filterset_fields = ["category", "priority", "is_read", "hospital"]
    ordering_fields = ["created_at", "priority", "is_read"]

    def get_permissions(self):
        if self.action in {"list", "retrieve", "mark_read", "mark_all_read", "unread_count"}:
            return [permissions.IsAuthenticated()]
        return [RoleBasedPermission()]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        scope = self.request.query_params.get("scope")
        if scope == "hospital" and (user.is_superuser or user.role in ADMIN_ROLES):
            return qs
        return qs.filter(recipient=user)

    @action(detail=True, methods=["post"])
    def mark_read(self, request, pk=None):
        notification = self.get_object()
        if not notification.is_read:
            notification.is_read = True
            notification.read_at = timezone.now()
            notification.save(update_fields=["is_read", "read_at", "updated_at"])
        return Response(NotificationSerializer(notification).data)

    @action(detail=False, methods=["post"])
    def mark_all_read(self, request):
        now = timezone.now()
        updated = (
            Notification.objects.filter(
                recipient=request.user,
                is_active=True,
                is_read=False,
            ).update(is_read=True, read_at=now, updated_at=now)
        )
        return Response({"marked_read": updated, "unread_count": 0})

    @action(detail=False, methods=["get"])
    def unread_count(self, request):
        count = Notification.objects.filter(
            recipient=request.user,
            is_active=True,
            is_read=False,
        ).count()
        return Response({"unread_count": count})


class NotificationTemplateViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """Hospital-scoped notification template registry."""

    queryset = NotificationTemplate.objects.select_related("hospital").all()
    serializer_class = NotificationTemplateSerializer
    allowed_roles = ADMIN_ROLES
    read_roles = ADMIN_ROLES
    search_fields = ["code", "subject_template", "body_template"]
    filterset_fields = ["channel", "hospital"]
    ordering_fields = ["code", "channel", "created_at"]
