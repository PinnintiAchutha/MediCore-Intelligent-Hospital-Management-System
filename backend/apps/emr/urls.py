from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.emr.views import (
    AllergyViewSet,
    ClinicalNoteViewSet,
    ClinicalSafetyCheckView,
    DiagnosisViewSet,
    MedicalRecordViewSet,
    VitalSignViewSet,
)

router = DefaultRouter()
router.register("medical-records", MedicalRecordViewSet, basename="medical-record")
router.register("vitals", VitalSignViewSet, basename="vital-sign")
router.register("allergies", AllergyViewSet, basename="allergy")
router.register("diagnoses", DiagnosisViewSet, basename="diagnosis")
router.register("clinical-notes", ClinicalNoteViewSet, basename="clinical-note")

urlpatterns = [
    path("clinical-safety-check/", ClinicalSafetyCheckView.as_view(), name="emr-clinical-safety-check"),
    path("", include(router.urls)),
]
