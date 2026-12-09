from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.patients.views import PatientDocumentViewSet, PatientViewSet

router = DefaultRouter()
router.register("patients", PatientViewSet, basename="patient")
router.register("documents", PatientDocumentViewSet, basename="patient-document")

urlpatterns = [
    path("", include(router.urls)),
]
