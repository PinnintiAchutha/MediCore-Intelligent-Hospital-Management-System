"""Serializers for Notifications and Notification Templates."""
from __future__ import annotations

from rest_framework import serializers

from apps.notifications.models import Notification, NotificationTemplate


class NotificationSerializer(serializers.ModelSerializer):
    recipient_email = serializers.EmailField(source="recipient.email", read_only=True)
    recipient_name = serializers.SerializerMethodField()
    hospital_name = serializers.CharField(source="hospital.name", read_only=True)

    class Meta:
        model = Notification
        fields = [
            "id",
            "hospital",
            "hospital_name",
            "recipient",
            "recipient_email",
            "recipient_name",
            "title",
            "message",
            "category",
            "priority",
            "is_read",
            "read_at",
            "action_url",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "hospital", "read_at", "created_at", "updated_at"]

    def get_recipient_name(self, obj: Notification) -> str:
        if not obj.recipient:
            return ""
        return obj.recipient.get_full_name() or obj.recipient.email


class NotificationTemplateSerializer(serializers.ModelSerializer):
    hospital_name = serializers.CharField(source="hospital.name", read_only=True)

    class Meta:
        model = NotificationTemplate
        fields = [
            "id",
            "hospital",
            "hospital_name",
            "code",
            "channel",
            "subject_template",
            "body_template",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "hospital", "created_at", "updated_at"]
