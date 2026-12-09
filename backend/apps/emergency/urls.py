from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.emergency.views import EmergencyVisitViewSet, TriageAssessmentViewSet

router = DefaultRouter()
router.register("visits", EmergencyVisitViewSet, basename="emergency-visit")
router.register("triage", TriageAssessmentViewSet, basename="triage-assessment")

urlpatterns = [
    path("", include(router.urls)),
]
