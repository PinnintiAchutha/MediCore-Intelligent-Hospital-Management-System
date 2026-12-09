"""Views for Analytics Dashboard, CSV Exports, AI Proxy, ReportSnapshots, and AIForecastRuns."""
from __future__ import annotations

import csv

import httpx
from common.mixins import HospitalTenantQuerysetMixin
from common.permissions import (
    ADMIN_ROLES,
    CLINICAL_ROLES,
    INVENTORY_ROLES,
    ROLE_ACCOUNTANT,
    ROLE_HOSPITAL_ADMIN,
    ROLE_HR_MANAGER,
    ROLE_LAB_TECH,
    ROLE_PHARMACIST,
    ROLE_SUPER_ADMIN,
    user_has_role,
)
from django.conf import settings
from django.http import HttpResponse
from django.utils import timezone
from rest_framework import permissions, status, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.analytics.cohort_service import (
    compute_clinical_cohort_metrics,
    compute_pharmacy_abc_ved,
)
from apps.analytics.compliance_reporter import build_compliance_readiness_report
from apps.analytics.export_service import build_executive_xlsx_bytes
from apps.analytics.management.commands.verify_data_integrity import collect_integrity_report
from apps.analytics.models import AIForecastRun, ReportSnapshot
from apps.analytics.patient_flow_service import compute_patient_flow_funnel
from apps.analytics.report_builders import build_executive_telemetry
from apps.analytics.serializers import (
    AIForecastRunSerializer,
    AIProxyRequestSerializer,
    ReportSnapshotSerializer,
)
from apps.analytics.services import build_csv_export, build_dashboard_payload
from apps.hospitals.models import Hospital

ANALYTICS_READ_ROLES = {
    ROLE_SUPER_ADMIN,
    ROLE_HOSPITAL_ADMIN,
    ROLE_DOCTOR := "doctor",
    ROLE_NURSE := "nurse",
    ROLE_RECEPTIONIST := "receptionist",
    ROLE_PHARMACIST,
    ROLE_LAB_TECH,
    ROLE_ACCOUNTANT,
    ROLE_HR_MANAGER,
}

AI_ENDPOINT_MAP: dict[str, tuple[str, str, str]] = {
    "forecast/admissions": ("POST", "/api/v1/ai/forecast/admissions", "admission_forecast"),
    "/api/v1/ai/forecast/admissions": ("POST", "/api/v1/ai/forecast/admissions", "admission_forecast"),
    "admission_forecast": ("POST", "/api/v1/ai/forecast/admissions", "admission_forecast"),
    "predict/noshow": ("POST", "/api/v1/ai/predict/noshow", "noshow_prediction"),
    "/api/v1/ai/predict/noshow": ("POST", "/api/v1/ai/predict/noshow", "noshow_prediction"),
    "noshow_prediction": ("POST", "/api/v1/ai/predict/noshow", "noshow_prediction"),
    "forecast/medicine": ("POST", "/api/v1/ai/forecast/medicine", "medicine_forecast"),
    "/api/v1/ai/forecast/medicine": ("POST", "/api/v1/ai/forecast/medicine", "medicine_forecast"),
    "medicine_forecast": ("POST", "/api/v1/ai/forecast/medicine", "medicine_forecast"),
    "optimize/resources": ("POST", "/api/v1/ai/optimize/resources", "resource_optimization"),
    "/api/v1/ai/optimize/resources": ("POST", "/api/v1/ai/optimize/resources", "resource_optimization"),
    "resource_optimization": ("POST", "/api/v1/ai/optimize/resources", "resource_optimization"),
    "ocr/extract": ("POST", "/api/v1/ai/ocr/extract", "document_ocr"),
    "/api/v1/ai/ocr/extract": ("POST", "/api/v1/ai/ocr/extract", "document_ocr"),
    "document_ocr": ("POST", "/api/v1/ai/ocr/extract", "document_ocr"),
    "train": ("POST", "/api/v1/ai/train", "model_training"),
    "/api/v1/ai/train": ("POST", "/api/v1/ai/train", "model_training"),
    "models": ("GET", "/api/v1/ai/models", "model_registry"),
    "/api/v1/ai/models": ("GET", "/api/v1/ai/models", "model_registry"),
    "health": ("GET", "/api/v1/ai/health", "ai_health"),
    "/api/v1/ai/health": ("GET", "/api/v1/ai/health", "ai_health"),
}


def _resolve_hospital_scope(request, explicit_hospital: str | None = None) -> tuple[str | None, bool]:
    user = request.user
    is_super = bool(getattr(user, "is_superuser", False) or getattr(user, "role", None) == ROLE_SUPER_ADMIN)
    if is_super:
        return (explicit_hospital or request.query_params.get("hospital") or None), False
    return (str(user.hospital_id) if user.hospital_id else None), True


class AnalyticsDashboardView(APIView):
    """Role-aware hospital/global analytics KPIs and Recharts time-series aggregations."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        requested_hospital = request.query_params.get("hospital")
        payload = build_dashboard_payload(request.user, requested_hospital_id=requested_hospital)
        return Response(payload)


class ExportCSVView(APIView):
    """Downloadable CSV report generated directly from database records."""

    permission_classes = [permissions.IsAuthenticated]

    REPORT_ROLE_MAP = {
        "financial": ADMIN_ROLES | {ROLE_ACCOUNTANT},
        "clinical": CLINICAL_ROLES | {ROLE_LAB_TECH, ROLE_PHARMACIST},
        "inventory": INVENTORY_ROLES | {ROLE_PHARMACIST},
    }

    def get(self, request):
        report_type = (request.query_params.get("report_type") or "").strip().lower()
        if report_type not in self.REPORT_ROLE_MAP:
            return Response(
                {
                    "error": True,
                    "detail": "Invalid report_type. Must be one of: financial, clinical, inventory.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not user_has_role(request.user, self.REPORT_ROLE_MAP[report_type]):
            return Response(
                {"error": True, "detail": f"Your role is not authorized to export {report_type} reports."},
                status=status.HTTP_403_FORBIDDEN,
            )

        hospital_id, enforce_hospital = _resolve_hospital_scope(request)
        headers, rows = build_csv_export(report_type, hospital_id, enforce_hospital)

        stamp = timezone.now().strftime("%Y%m%d_%H%M%S")
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="medicore_{report_type}_{stamp}.csv"'

        writer = csv.writer(response)
        writer.writerow(headers)
        writer.writerows(rows)
        return response


class AIProxyView(APIView):
    """Secure backend proxy to the local FastAPI AI microservice with AIForecastRun logging."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if not user_has_role(request.user, ANALYTICS_READ_ROLES):
            return Response(
                {"error": True, "detail": "Not authorized to inspect AI service status."},
                status=status.HTTP_403_FORBIDDEN,
            )
        base_url = settings.AI_SERVICE_URL.rstrip("/")
        headers = {"X-Service-Token": settings.AI_SERVICE_SHARED_SECRET}
        try:
            with httpx.Client(timeout=8.0) as client:
                health_resp = client.get(f"{base_url}/api/v1/ai/health", headers=headers)
                health_data = health_resp.json() if health_resp.content else {}
                models_resp = client.get(f"{base_url}/api/v1/ai/models", headers=headers)
                models_data = models_resp.json() if models_resp.status_code == 200 and models_resp.content else {}
            return Response({"status": "online", "health": health_data, "models": models_data})
        except httpx.RequestError as exc:
            return Response(
                {
                    "status": "offline",
                    "error": True,
                    "detail": f"AI service unavailable at {base_url}: {exc}",
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

    def post(self, request):
        if not user_has_role(request.user, ANALYTICS_READ_ROLES):
            return Response(
                {"error": True, "detail": "Your role is not authorized to invoke AI forecasts."},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = AIProxyRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        endpoint_key = serializer.validated_data["endpoint"].strip().lstrip("/")
        lookup_key = endpoint_key
        if lookup_key not in AI_ENDPOINT_MAP:
            lookup_key = "/" + endpoint_key
        if lookup_key not in AI_ENDPOINT_MAP:
            return Response(
                {
                    "error": True,
                    "detail": "Unsupported AI endpoint.",
                    "supported_endpoints": [
                        "forecast/admissions",
                        "predict/noshow",
                        "forecast/medicine",
                        "optimize/resources",
                        "ocr/extract",
                        "train",
                        "models",
                        "health",
                    ],
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        method, path, model_name = AI_ENDPOINT_MAP[lookup_key]
        payload = serializer.validated_data.get("payload") or {}
        base_url = settings.AI_SERVICE_URL.rstrip("/")
        target_url = f"{base_url}{path}"
        headers = {"X-Service-Token": settings.AI_SERVICE_SHARED_SECRET}

        try:
            with httpx.Client(timeout=20.0) as client:
                if method == "GET":
                    upstream = client.get(target_url, params=payload, headers=headers)
                else:
                    upstream = client.post(target_url, json=payload, headers=headers)
        except httpx.TimeoutException:
            return Response(
                {"error": True, "detail": "AI microservice request timed out."},
                status=status.HTTP_504_GATEWAY_TIMEOUT,
            )
        except httpx.RequestError as exc:
            return Response(
                {
                    "error": True,
                    "detail": f"AI microservice is offline or unreachable ({exc}).",
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        try:
            response_data = upstream.json()
        except ValueError:
            response_data = {"raw_text": upstream.text}

        if upstream.status_code >= 400:
            return Response(
                {
                    "error": True,
                    "upstream_status": upstream.status_code,
                    "detail": response_data,
                },
                status=upstream.status_code,
            )

        hospital_id, _ = _resolve_hospital_scope(
            request,
            explicit_hospital=str(serializer.validated_data["hospital"])
            if serializer.validated_data.get("hospital")
            else None,
        )
        if not hospital_id:
            first_hospital = Hospital.objects.filter(is_active=True).values_list("id", flat=True).first()
            hospital_id = str(first_hospital) if first_hospital else None

        forecast_run_id = None
        if hospital_id and method == "POST":
            accuracy_metrics = {}
            if isinstance(response_data, dict):
                accuracy_metrics = (
                    response_data.get("accuracy_metrics")
                    or response_data.get("metrics")
                    or response_data.get("model_metrics")
                    or {}
                )
            run = AIForecastRun.objects.create(
                hospital_id=hospital_id,
                model_name=model_name,
                input_summary_json=payload if isinstance(payload, dict) else {"input": payload},
                prediction_output_json=response_data if isinstance(response_data, dict) else {"output": response_data},
                accuracy_metrics_json=accuracy_metrics if isinstance(accuracy_metrics, dict) else {},
                created_by=request.user,
            )
            forecast_run_id = str(run.id)

        return Response(
            {
                "forecast_run_id": forecast_run_id,
                "model_name": model_name,
                "endpoint": path,
                "result": response_data,
            },
            status=status.HTTP_200_OK,
        )


class ReportSnapshotViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """Persisted report snapshots scoped to hospital."""

    queryset = ReportSnapshot.objects.select_related("hospital", "generated_by").all()
    serializer_class = ReportSnapshotSerializer
    allowed_roles = ADMIN_ROLES | {ROLE_ACCOUNTANT, ROLE_HR_MANAGER}
    read_roles = ANALYTICS_READ_ROLES
    search_fields = ["title", "report_type"]
    filterset_fields = ["report_type", "hospital"]
    ordering_fields = ["generated_at", "created_at", "report_type"]

    def perform_create(self, serializer):
        hospital_id = self.get_hospital_id()
        if not hospital_id:
            hospital_id = Hospital.objects.filter(is_active=True).values_list("id", flat=True).first()
        kwargs = {"generated_by": self.request.user}
        if hospital_id and "hospital" not in serializer.validated_data:
            kwargs["hospital_id"] = hospital_id
        if not serializer.validated_data.get("summary_json"):
            kwargs["summary_json"] = build_dashboard_payload(
                self.request.user,
                requested_hospital_id=str(hospital_id) if hospital_id else None,
            ).get("summary", {})
        serializer.save(**kwargs)


class AIForecastRunViewSet(HospitalTenantQuerysetMixin, viewsets.ReadOnlyModelViewSet):
    """Read-only history of AI forecast runs."""

    queryset = AIForecastRun.objects.select_related("hospital", "created_by").all()
    serializer_class = AIForecastRunSerializer
    allowed_roles = ANALYTICS_READ_ROLES
    read_roles = ANALYTICS_READ_ROLES
    search_fields = ["model_name"]
    filterset_fields = ["model_name", "hospital"]
    ordering_fields = ["created_at", "model_name"]


class ClinicalCohortsView(APIView):
    """IPD Length-of-Stay cohort and diagnostic turnaround SLA metrics."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if not user_has_role(request.user, ANALYTICS_READ_ROLES):
            return Response({"error": True, "detail": "Forbidden"}, status=status.HTTP_403_FORBIDDEN)
        hospital_id, enforce_hospital = _resolve_hospital_scope(request)
        if enforce_hospital and not hospital_id:
            return Response({"error": True, "detail": "Hospital scope required"}, status=400)
        return Response(compute_clinical_cohort_metrics(hospital_id=hospital_id))


class PharmacyAbcVedView(APIView):
    """Pharmacy inventory ABC/VED classification matrix."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if not user_has_role(request.user, ANALYTICS_READ_ROLES):
            return Response({"error": True, "detail": "Forbidden"}, status=status.HTTP_403_FORBIDDEN)
        hospital_id, enforce_hospital = _resolve_hospital_scope(request)
        if enforce_hospital and not hospital_id:
            return Response({"error": True, "detail": "Hospital scope required"}, status=400)
        return Response(compute_pharmacy_abc_ved(hospital_id=hospital_id))


class ExportXlsxView(APIView):
    """Download multi-sheet Excel executive workbook."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if not user_has_role(request.user, ADMIN_ROLES | {ROLE_ACCOUNTANT}):
            return Response({"error": True, "detail": "Forbidden"}, status=status.HTTP_403_FORBIDDEN)
        hospital_id, enforce_hospital = _resolve_hospital_scope(request)
        if enforce_hospital and not hospital_id:
            return Response({"error": True, "detail": "Hospital scope required"}, status=400)
        xlsx_bytes = build_executive_xlsx_bytes(hospital_id=hospital_id)
        resp = HttpResponse(
            xlsx_bytes,
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        resp["Content-Disposition"] = 'attachment; filename="medicore-executive-report.xlsx"'
        return resp


class ExecutiveTelemetryView(APIView):
    """Executive operational telemetry across bed turnover, ALOS, lab TAT, and revenue efficiency."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if not user_has_role(request.user, ANALYTICS_READ_ROLES):
            return Response({"error": True, "detail": "Forbidden"}, status=status.HTTP_403_FORBIDDEN)
        hospital_id, enforce_hospital = _resolve_hospital_scope(request)
        if enforce_hospital and not hospital_id:
            return Response({"error": True, "detail": "Hospital scope required"}, status=400)
        try:
            lookback_days = int(request.query_params.get("days", 30))
        except ValueError:
            lookback_days = 30
        lookback_days = max(1, min(lookback_days, 365))
        return Response(build_executive_telemetry(hospital_id=hospital_id, lookback_days=lookback_days))


class DataIntegrityCheckView(APIView):
    """Run live cross-module database integrity checks."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if not user_has_role(request.user, ADMIN_ROLES):
            return Response({"error": True, "detail": "Forbidden"}, status=status.HTTP_403_FORBIDDEN)
        return Response(collect_integrity_report())


class ComplianceReadinessView(APIView):
    """Return automated technical privacy & operational readiness scorecard."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if not user_has_role(request.user, ADMIN_ROLES):
            return Response({"error": True, "detail": "Forbidden"}, status=status.HTTP_403_FORBIDDEN)
        hospital_id, enforce_hospital = _resolve_hospital_scope(request)
        if enforce_hospital and not hospital_id:
            return Response({"error": True, "detail": "Hospital scope required"}, status=400)
        return Response(build_compliance_readiness_report(hospital_id=hospital_id))


class PatientFlowView(APIView):
    """Return longitudinal hospital patient flow funnel and ER intake blocks."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if not user_has_role(request.user, ANALYTICS_READ_ROLES):
            return Response({"error": True, "detail": "Forbidden"}, status=status.HTTP_403_FORBIDDEN)
        hospital_id, enforce_hospital = _resolve_hospital_scope(request)
        if enforce_hospital and not hospital_id:
            return Response({"error": True, "detail": "Hospital scope required"}, status=400)
        try:
            days = int(request.query_params.get("days", 30))
        except ValueError:
            days = 30
        days = max(1, min(days, 365))
        return Response(compute_patient_flow_funnel(hospital_id=hospital_id, days=days))
