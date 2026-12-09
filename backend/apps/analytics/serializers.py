"""Serializers for ReportSnapshot, AIForecastRun, and AI Proxy payloads."""
from __future__ import annotations

from rest_framework import serializers

from apps.analytics.models import AIForecastRun, ReportSnapshot


class ReportSnapshotSerializer(serializers.ModelSerializer):
    hospital_name = serializers.CharField(source="hospital.name", read_only=True)
    generated_by_name = serializers.SerializerMethodField()

    class Meta:
        model = ReportSnapshot
        fields = [
            "id",
            "hospital",
            "hospital_name",
            "report_type",
            "title",
            "parameters_json",
            "summary_json",
            "generated_by",
            "generated_by_name",
            "generated_at",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "generated_by", "generated_at", "created_at", "updated_at"]

    def get_generated_by_name(self, obj: ReportSnapshot) -> str:
        if not obj.generated_by:
            return ""
        return obj.generated_by.get_full_name() or obj.generated_by.email


class AIForecastRunSerializer(serializers.ModelSerializer):
    hospital_name = serializers.CharField(source="hospital.name", read_only=True)
    created_by_name = serializers.SerializerMethodField()

    class Meta:
        model = AIForecastRun
        fields = [
            "id",
            "hospital",
            "hospital_name",
            "model_name",
            "input_summary_json",
            "prediction_output_json",
            "accuracy_metrics_json",
            "created_by",
            "created_by_name",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_by", "created_at", "updated_at"]

    def get_created_by_name(self, obj: AIForecastRun) -> str:
        if not obj.created_by:
            return ""
        return obj.created_by.get_full_name() or obj.created_by.email


class AIProxyRequestSerializer(serializers.Serializer):
    endpoint = serializers.CharField(max_length=120)
    payload = serializers.DictField(required=False, default=dict)
    hospital = serializers.UUIDField(required=False, allow_null=True)
