from rest_framework import serializers

from apps.audit.models import AuditLog, SecurityAlert


class AuditLogSerializer(serializers.ModelSerializer):
    actor_email = serializers.CharField(source="actor.email", read_only=True)

    class Meta:
        model = AuditLog
        fields = [
            "id",
            "hospital",
            "actor",
            "actor_email",
            "action",
            "resource_type",
            "resource_id",
            "method",
            "path",
            "status_code",
            "ip_address",
            "user_agent",
            "changes_json",
            "timestamp",
        ]


class SecurityAlertSerializer(serializers.ModelSerializer):
    user_email = serializers.CharField(source="user.email", read_only=True)

    class Meta:
        model = SecurityAlert
        fields = [
            "id",
            "hospital",
            "alert_type",
            "severity",
            "source_ip",
            "user",
            "user_email",
            "description",
            "is_resolved",
            "resolved_by",
            "resolved_at",
            "detected_at",
        ]
        read_only_fields = ["id", "detected_at", "resolved_by", "resolved_at"]
