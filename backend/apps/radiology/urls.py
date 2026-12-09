from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.radiology.views import ImagingRecordViewSet, RadiologyOrderViewSet

router = DefaultRouter()
router.register("orders", RadiologyOrderViewSet, basename="radiology-order")
router.register("records", ImagingRecordViewSet, basename="imaging-record")

urlpatterns = [
    path("", include(router.urls)),
]
