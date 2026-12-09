from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.analytics.views import (
    AIForecastRunViewSet,
    AIProxyView,
    AnalyticsDashboardView,
    ClinicalCohortsView,
    ComplianceReadinessView,
    DataIntegrityCheckView,
    ExecutiveTelemetryView,
    ExportCSVView,
    ExportXlsxView,
    PatientFlowView,
    PharmacyAbcVedView,
    ReportSnapshotViewSet,
)

router = DefaultRouter()
router.register("reports", ReportSnapshotViewSet, basename="report-snapshot")
router.register("ai-runs", AIForecastRunViewSet, basename="ai-forecast-run")

urlpatterns = [
    path("dashboard/", AnalyticsDashboardView.as_view(), name="analytics-dashboard"),
    path("clinical-cohorts/", ClinicalCohortsView.as_view(), name="analytics-clinical-cohorts"),
    path("pharmacy-abc-ved/", PharmacyAbcVedView.as_view(), name="analytics-pharmacy-abc-ved"),
    path("export-csv/", ExportCSVView.as_view(), name="analytics-export-csv"),
    path("export-xlsx/", ExportXlsxView.as_view(), name="analytics-export-xlsx"),
    path("executive-summary/", ExecutiveTelemetryView.as_view(), name="analytics-executive-summary"),
    path("integrity-check/", DataIntegrityCheckView.as_view(), name="analytics-integrity-check"),
    path("compliance-readiness/", ComplianceReadinessView.as_view(), name="analytics-compliance-readiness"),
    path("patient-flow/", PatientFlowView.as_view(), name="analytics-patient-flow"),
    path("ai-proxy/", AIProxyView.as_view(), name="analytics-ai-proxy"),
    path("", include(router.urls)),
]
