from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.surgery.views import OperationTheatreViewSet, SurgeryScheduleViewSet

router = DefaultRouter()
router.register("theatres", OperationTheatreViewSet, basename="operation-theatre")
router.register("schedules", SurgeryScheduleViewSet, basename="surgery-schedule")

urlpatterns = [
    path("", include(router.urls)),
]
