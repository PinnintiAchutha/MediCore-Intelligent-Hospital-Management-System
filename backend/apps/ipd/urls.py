from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.ipd.views import (
    DischargeSummaryViewSet,
    IPDAdmissionViewSet,
    IPDRoundNoteViewSet,
)

router = DefaultRouter()
router.register("admissions", IPDAdmissionViewSet, basename="ipd-admission")
router.register("round-notes", IPDRoundNoteViewSet, basename="ipd-round-note")
router.register("discharge-summaries", DischargeSummaryViewSet, basename="discharge-summary")

urlpatterns = [
    path("", include(router.urls)),
]
