"""Root URL configuration for MediCore Enterprise Hospital Management System."""
from __future__ import annotations

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView


def health_check(_request):
    return JsonResponse({"status": "ok", "service": "medicore-backend", "version": "1.0.0"})


urlpatterns = [
    path("admin/", admin.site.urls),
    path("health/", health_check, name="health-check"),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/v1/auth/", include("apps.accounts.urls")),
    path("api/v1/hospitals/", include("apps.hospitals.urls")),
    path("api/v1/patients/", include("apps.patients.urls")),
    path("api/v1/emr/", include("apps.emr.urls")),
    path("api/v1/doctors/", include("apps.doctors.urls")),
    path("api/v1/appointments/", include("apps.appointments.urls")),
    path("api/v1/opd/", include("apps.opd.urls")),
    path("api/v1/ipd/", include("apps.ipd.urls")),
    path("api/v1/emergency/", include("apps.emergency.urls")),
    path("api/v1/wards/", include("apps.wards.urls")),
    path("api/v1/nursing/", include("apps.nursing.urls")),
    path("api/v1/pharmacy/", include("apps.pharmacy.urls")),
    path("api/v1/laboratory/", include("apps.laboratory.urls")),
    path("api/v1/radiology/", include("apps.radiology.urls")),
    path("api/v1/billing/", include("apps.billing.urls")),
    path("api/v1/insurance/", include("apps.insurance.urls")),
    path("api/v1/inventory/", include("apps.inventory.urls")),
    path("api/v1/hr/", include("apps.hr.urls")),
    path("api/v1/surgery/", include("apps.surgery.urls")),
    path("api/v1/notifications/", include("apps.notifications.urls")),
    path("api/v1/audit/", include("apps.audit.urls")),
    path("api/v1/analytics/", include("apps.analytics.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
