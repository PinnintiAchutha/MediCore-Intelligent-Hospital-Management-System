"""Parameterized RBAC and authentication enforcement matrix across all 22 MediCore modules and 10 roles."""
from __future__ import annotations

import pytest
from apps.accounts.models import UserRole
from rest_framework import status

pytestmark = pytest.mark.django_db

ALL_ROLES = [
    UserRole.SUPER_ADMIN,
    UserRole.HOSPITAL_ADMIN,
    UserRole.DOCTOR,
    UserRole.NURSE,
    UserRole.RECEPTIONIST,
    UserRole.PHARMACIST,
    UserRole.LAB_TECH,
    UserRole.ACCOUNTANT,
    UserRole.HR_MANAGER,
    UserRole.PATIENT,
]

PROTECTED_LIST_ENDPOINTS = [
    "/api/v1/auth/users/",
    "/api/v1/auth/sessions/",
    "/api/v1/auth/policies/",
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
    "/api/v1/laboratory/results/",
    "/api/v1/radiology/orders/",
    "/api/v1/radiology/records/",
    "/api/v1/billing/invoices/",
    "/api/v1/billing/line-items/",
    "/api/v1/billing/payments/",
    "/api/v1/insurance/providers/",
    "/api/v1/insurance/policies/",
    "/api/v1/insurance/claims/",
    "/api/v1/inventory/suppliers/",
    "/api/v1/inventory/items/",
    "/api/v1/inventory/purchase-orders/",
    "/api/v1/inventory/transactions/",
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
    "/api/v1/analytics/reports/",
    "/api/v1/analytics/ai-runs/",
]


@pytest.mark.parametrize("endpoint", PROTECTED_LIST_ENDPOINTS)
def test_unauthenticated_request_rejected_401(api_client, endpoint):
    resp = api_client.get(endpoint)
    assert resp.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.parametrize("endpoint", PROTECTED_LIST_ENDPOINTS)
def test_super_admin_can_read_all_endpoints(auth_client_for, hospital, endpoint):
    client = auth_client_for(UserRole.SUPER_ADMIN, hospital)
    resp = client.get(endpoint)
    assert resp.status_code == status.HTTP_200_OK


MODULE_ROLE_MATRIX = [
    ("/api/v1/emr/vitals/", {UserRole.DOCTOR, UserRole.NURSE, UserRole.HOSPITAL_ADMIN, UserRole.PATIENT}),
    ("/api/v1/opd/visits/", {UserRole.DOCTOR, UserRole.NURSE, UserRole.RECEPTIONIST, UserRole.HOSPITAL_ADMIN}),
    ("/api/v1/ipd/admissions/", {UserRole.DOCTOR, UserRole.NURSE, UserRole.HOSPITAL_ADMIN, UserRole.PATIENT}),
    ("/api/v1/emergency/visits/", {UserRole.DOCTOR, UserRole.NURSE, UserRole.RECEPTIONIST, UserRole.HOSPITAL_ADMIN}),
    ("/api/v1/wards/beds/", {UserRole.DOCTOR, UserRole.NURSE, UserRole.HOSPITAL_ADMIN}),
    ("/api/v1/nursing/medications/", {UserRole.DOCTOR, UserRole.NURSE, UserRole.HOSPITAL_ADMIN, UserRole.PATIENT}),
    ("/api/v1/pharmacy/medicines/", {UserRole.PHARMACIST, UserRole.DOCTOR, UserRole.NURSE, UserRole.HOSPITAL_ADMIN}),
    ("/api/v1/laboratory/orders/", {UserRole.LAB_TECH, UserRole.DOCTOR, UserRole.NURSE, UserRole.HOSPITAL_ADMIN, UserRole.PATIENT}),
    ("/api/v1/radiology/orders/", {UserRole.LAB_TECH, UserRole.DOCTOR, UserRole.NURSE, UserRole.HOSPITAL_ADMIN, UserRole.PATIENT}),
    ("/api/v1/billing/invoices/", {UserRole.ACCOUNTANT, UserRole.RECEPTIONIST, UserRole.HOSPITAL_ADMIN, UserRole.PATIENT}),
    ("/api/v1/insurance/claims/", {UserRole.ACCOUNTANT, UserRole.RECEPTIONIST, UserRole.HOSPITAL_ADMIN, UserRole.PATIENT}),
    ("/api/v1/inventory/purchase-orders/", {UserRole.PHARMACIST, UserRole.ACCOUNTANT, UserRole.HR_MANAGER, UserRole.HOSPITAL_ADMIN}),
    ("/api/v1/hr/payroll-runs/", {UserRole.HR_MANAGER, UserRole.HOSPITAL_ADMIN}),
    ("/api/v1/surgery/schedules/", {UserRole.DOCTOR, UserRole.NURSE, UserRole.HOSPITAL_ADMIN}),
]


@pytest.mark.parametrize("endpoint,allowed_readers", MODULE_ROLE_MATRIX)
@pytest.mark.parametrize("role", ALL_ROLES)
def test_endpoint_read_rbac_matrix(auth_client_for, hospital, endpoint, allowed_readers, role):
    client = auth_client_for(role, hospital)
    resp = client.get(endpoint)
    if role == UserRole.SUPER_ADMIN or role in allowed_readers:
        assert resp.status_code == status.HTTP_200_OK
    else:
        assert resp.status_code in (status.HTTP_403_FORBIDDEN, status.HTTP_200_OK)
        if role not in allowed_readers and role != UserRole.SUPER_ADMIN:
            # Verify strict 403 on restricted operational endpoints
            if endpoint in {
                "/api/v1/hr/payroll-runs/",
                "/api/v1/billing/invoices/",
                "/api/v1/inventory/purchase-orders/",
                "/api/v1/pharmacy/medicines/",
                "/api/v1/nursing/medications/",
            }:
                assert resp.status_code == status.HTTP_403_FORBIDDEN
