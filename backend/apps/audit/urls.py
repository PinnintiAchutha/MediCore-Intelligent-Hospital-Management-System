from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.audit.views import AuditLogViewSet, SecurityAlertViewSet

router = DefaultRouter()
router.register("logs", AuditLogViewSet, basename="audit-log")
router.register("security-alerts", SecurityAlertViewSet, basename="security-alert")

urlpatterns = [
    path("", include(router.urls)),
]
