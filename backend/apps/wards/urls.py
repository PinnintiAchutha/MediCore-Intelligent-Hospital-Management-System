from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.wards.views import BedAllocationViewSet, BedViewSet, WardViewSet

router = DefaultRouter()
router.register("wards", WardViewSet, basename="ward")
router.register("beds", BedViewSet, basename="bed")
router.register("allocations", BedAllocationViewSet, basename="bed-allocation")

urlpatterns = [
    path("", include(router.urls)),
]
