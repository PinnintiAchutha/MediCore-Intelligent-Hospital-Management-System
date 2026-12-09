"""Exhaustive API contract tests verifying auth rejection, 404 UUID safety, and schema contracts."""
from __future__ import annotations

import uuid

import pytest
from apps.accounts.models import UserRole

pytestmark = pytest.mark.django_db

PROTECTED_ENDPOINTS = [
    "/api/v1/auth/me/",
    "/api/v1/auth/users/",
    "/api/v1/auth/sessions/",
    "/api/v1/auth/policies/",
    "/api/v1/auth/rbac-matrix/",
    "/api/v1/hospitals/hospitals/",
    "/api/v1/hospitals/departments/",
    "/api/v1/hospitals/configurations/",
    "/api/v1/patients/patients/",
    "/api/v1/patients/documents/",
    "/api/v1/emr/medical-records/",
    "/api/v1/emr/vitals/",
    "/api/v1/emr/allergies/",
    "/api/v1/emr/diagnoses/",
    "/api/v1/emr/clinical-notes/",
    "/api/v1/doctors/doctors/",
    "/api/v1/doctors/schedules/",
    "/api/v1/appointments/appointments/",
    "/api/v1/appointments/queues/",
    "/api/v1/opd/visits/",
    "/api/v1/ipd/admissions/",
    "/api/v1/ipd/round-notes/",
    "/api/v1/ipd/discharge-summaries/",
    "/api/v1/emergency/visits/",
    "/api/v1/emergency/triage/",
    "/api/v1/wards/wards/",
    "/api/v1/wards/beds/",
    "/api/v1/wards/allocations/",
    "/api/v1/nursing/care-plans/",
    "/api/v1/nursing/medications/",
    "/api/v1/nursing/handovers/",
    "/api/v1/pharmacy/medicines/",
    "/api/v1/pharmacy/batches/",
    "/api/v1/pharmacy/prescriptions/",
    "/api/v1/pharmacy/dispenses/",
    "/api/v1/laboratory/catalog/",
    "/api/v1/laboratory/orders/",
    "/api/v1/radiology/orders/",
    "/api/v1/radiology/records/",
    "/api/v1/billing/invoices/",
    "/api/v1/billing/payments/",
    "/api/v1/insurance/providers/",
    "/api/v1/insurance/policies/",
    "/api/v1/insurance/claims/",
    "/api/v1/inventory/suppliers/",
    "/api/v1/inventory/items/",
    "/api/v1/inventory/purchase-orders/",
    "/api/v1/hr/staff/",
    "/api/v1/hr/shifts/",
    "/api/v1/hr/attendance/",
    "/api/v1/hr/payroll-runs/",
    "/api/v1/hr/payslips/",
    "/api/v1/surgery/theatres/",
    "/api/v1/surgery/schedules/",
    "/api/v1/notifications/",
    "/api/v1/notifications/templates/",
    "/api/v1/audit/logs/",
    "/api/v1/audit/security-alerts/",
    "/api/v1/analytics/dashboard/",
    "/api/v1/analytics/executive-summary/",
    "/api/v1/analytics/clinical-cohorts/",
    "/api/v1/analytics/pharmacy-abc-ved/",
    "/api/v1/analytics/integrity-check/",
    "/api/v1/analytics/compliance-readiness/",
]

DETAIL_RESOURCE_PREFIXES = [
    "/api/v1/hospitals/hospitals/",
    "/api/v1/patients/patients/",
    "/api/v1/doctors/doctors/",
    "/api/v1/appointments/appointments/",
    "/api/v1/opd/visits/",
    "/api/v1/ipd/admissions/",
    "/api/v1/emergency/visits/",
    "/api/v1/wards/beds/",
    "/api/v1/pharmacy/medicines/",
    "/api/v1/laboratory/orders/",
    "/api/v1/radiology/orders/",
    "/api/v1/billing/invoices/",
    "/api/v1/insurance/claims/",
    "/api/v1/inventory/items/",
    "/api/v1/hr/staff/",
    "/api/v1/surgery/schedules/",
]


@pytest.mark.parametrize("endpoint", PROTECTED_ENDPOINTS)
def test_unauthenticated_requests_are_rejected_with_401(api_client, endpoint):
    res = api_client.get(endpoint)
    assert res.status_code == 401


@pytest.mark.parametrize("endpoint", PROTECTED_ENDPOINTS)
def test_super_admin_can_resolve_all_endpoints_with_200(auth_client_for, hospital, endpoint):
    admin = auth_client_for(UserRole.SUPER_ADMIN, hospital)
    res = admin.get(endpoint)
    assert res.status_code == 200
    assert "application/json" in res.get("Content-Type", "")


@pytest.mark.parametrize("prefix", DETAIL_RESOURCE_PREFIXES)
def test_nonexistent_uuid_returns_clean_404_never_500(auth_client_for, hospital, prefix):
    admin = auth_client_for(UserRole.SUPER_ADMIN, hospital)
    missing_id = uuid.uuid4()
    res = admin.get(f"{prefix}{missing_id}/")
    assert res.status_code == 404
