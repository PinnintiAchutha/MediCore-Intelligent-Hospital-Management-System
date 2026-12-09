from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.doctors.views import DoctorScheduleViewSet, DoctorViewSet

router = DefaultRouter()
router.register("doctors", DoctorViewSet, basename="doctor")
router.register("schedules", DoctorScheduleViewSet, basename="doctor-schedule")

urlpatterns = [
    path("", include(router.urls)),
]
