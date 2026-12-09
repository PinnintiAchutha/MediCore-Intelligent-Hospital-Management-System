from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.appointments.views import AppointmentQueueViewSet, AppointmentViewSet

router = DefaultRouter()
router.register("appointments", AppointmentViewSet, basename="appointment")
router.register("queues", AppointmentQueueViewSet, basename="appointment-queue")

urlpatterns = [
    path("", include(router.urls)),
]
