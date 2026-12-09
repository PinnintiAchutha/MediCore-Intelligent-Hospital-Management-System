from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.pharmacy.views import (
    MedicineBatchViewSet,
    MedicineViewSet,
    PharmacyDispenseViewSet,
    PrescriptionItemViewSet,
    PrescriptionViewSet,
)

router = DefaultRouter()
router.register("medicines", MedicineViewSet, basename="medicine")
router.register("batches", MedicineBatchViewSet, basename="medicine-batch")
router.register("prescriptions", PrescriptionViewSet, basename="prescription")
router.register("prescription-items", PrescriptionItemViewSet, basename="prescription-item")
router.register("dispenses", PharmacyDispenseViewSet, basename="pharmacy-dispense")

urlpatterns = [
    path("", include(router.urls)),
]
