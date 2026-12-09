from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.hospitals.views import (
    DepartmentViewSet,
    HospitalViewSet,
    SystemConfigurationViewSet,
)

router = DefaultRouter()
router.register("hospitals", HospitalViewSet, basename="hospital")
router.register("departments", DepartmentViewSet, basename="department")
router.register("configurations", SystemConfigurationViewSet, basename="system-configuration")

urlpatterns = [
    path("", include(router.urls)),
]
