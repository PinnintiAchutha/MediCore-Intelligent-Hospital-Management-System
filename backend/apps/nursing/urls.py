from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.nursing.views import (
    MedicationAdministrationViewSet,
    NursingCarePlanViewSet,
    NursingShiftHandoverViewSet,
)

router = DefaultRouter()
router.register("care-plans", NursingCarePlanViewSet, basename="nursing-care-plan")
router.register("medications", MedicationAdministrationViewSet, basename="medication-administration")
router.register("handovers", NursingShiftHandoverViewSet, basename="nursing-shift-handover")

urlpatterns = [
    path("", include(router.urls)),
]
