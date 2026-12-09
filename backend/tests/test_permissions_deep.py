"""Deep write-permission RBAC matrix tests across all 10 roles and protected modules."""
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

WRITE_PERMISSION_CASES = [
    ("/api/v1/hospitals/departments/", {"code": "X", "name": "X"}, {UserRole.SUPER_ADMIN, UserRole.HOSPITAL_ADMIN}),
    ("/api/v1/pharmacy/medicines/", {"sku": "X1", "name": "X", "generic_name": "X", "unit_price": "1.00"}, {UserRole.SUPER_ADMIN, UserRole.HOSPITAL_ADMIN, UserRole.PHARMACIST}),
    ("/api/v1/laboratory/catalog/", {"code": "LX", "name": "LX", "price": "10.00"}, {UserRole.SUPER_ADMIN, UserRole.HOSPITAL_ADMIN, UserRole.LAB_TECH}),
    ("/api/v1/billing/invoices/", {"encounter_type": "OPD"}, {UserRole.SUPER_ADMIN, UserRole.HOSPITAL_ADMIN, UserRole.ACCOUNTANT, UserRole.RECEPTIONIST}),
    ("/api/v1/insurance/providers/", {"code": "IX", "name": "IX"}, {UserRole.SUPER_ADMIN, UserRole.HOSPITAL_ADMIN, UserRole.ACCOUNTANT, UserRole.RECEPTIONIST}),
    ("/api/v1/inventory/suppliers/", {"code": "SX", "name": "SX", "phone": "123"}, {UserRole.SUPER_ADMIN, UserRole.HOSPITAL_ADMIN, UserRole.PHARMACIST, UserRole.ACCOUNTANT, UserRole.HR_MANAGER}),
    ("/api/v1/hr/payroll-runs/", {"payroll_month": 1, "payroll_year": 2026}, {UserRole.SUPER_ADMIN, UserRole.HOSPITAL_ADMIN, UserRole.HR_MANAGER}),
    ("/api/v1/surgery/theatres/", {"code": "OTX", "name": "OTX"}, {UserRole.SUPER_ADMIN, UserRole.HOSPITAL_ADMIN, UserRole.DOCTOR, UserRole.NURSE}),
]


@pytest.mark.parametrize("endpoint,payload,allowed_writers", WRITE_PERMISSION_CASES)
@pytest.mark.parametrize("role", ALL_ROLES)
def test_write_permission_denied_for_unauthorized_roles(
    auth_client_for, hospital, endpoint, payload, allowed_writers, role
):
    client = auth_client_for(role, hospital)
    resp = client.post(endpoint, payload, format="json")
    if role not in allowed_writers:
        assert resp.status_code == status.HTTP_403_FORBIDDEN
    else:
        # Authorized role passes permission check (201 or 400 validation if FK missing)
        assert resp.status_code != status.HTTP_403_FORBIDDEN
