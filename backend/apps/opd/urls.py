from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.opd.views import OPDVisitViewSet

router = DefaultRouter()
router.register("visits", OPDVisitViewSet, basename="opd-visit")

urlpatterns = [
    path("", include(router.urls)),
]
