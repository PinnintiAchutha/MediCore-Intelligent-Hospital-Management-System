from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.laboratory.views import (
    LabOrderViewSet,
    LabResultViewSet,
    LabTestCatalogViewSet,
)

router = DefaultRouter()
router.register("catalog", LabTestCatalogViewSet, basename="lab-test-catalog")
router.register("orders", LabOrderViewSet, basename="lab-order")
router.register("results", LabResultViewSet, basename="lab-result")

urlpatterns = [
    path("", include(router.urls)),
]
