"""Comprehensive tests for authentication, RBAC, MFA, encryption, file upload validation, and audit security."""
from __future__ import annotations

import pytest
from apps.accounts.models import RolePermissionPolicy, UserRole, UserSession
from apps.accounts.views import _totp_code
from apps.audit.models import AuditLog, SecurityAlert
from common.encryption import decrypt_value, encrypt_value, mask_sensitive
from common.validators import validate_uploaded_file
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework import status

pytestmark = pytest.mark.django_db


def test_patient_self_registration_forces_patient_role(api_client, hospital):
    resp = api_client.post(
        "/api/v1/auth/register/",
        {
            "email": "newpatient@example.com",
            "password": "StrongPassword@2026!",
            "first_name": "Meera",
            "last_name": "Sharma",
            "role": "super_admin",  # Attempt privilege escalation
            "hospital": str(hospital.id),
        },
        format="json",
    )
    assert resp.status_code == status.HTTP_201_CREATED
    assert resp.data["user"]["role"] == UserRole.PATIENT
    assert "access" in resp.data
    assert "refresh" in resp.data


def test_login_issues_jwt_and_creates_session_and_audit(api_client, user_factory, hospital):
    user = user_factory(role=UserRole.DOCTOR, hosp=hospital, email="doclogin@test.local", password="LoginPass@2026!")
    resp = api_client.post(
        "/api/v1/auth/login/",
        {"email": "doclogin@test.local", "password": "LoginPass@2026!"},
        format="json",
    )
    assert resp.status_code == status.HTTP_200_OK
    assert "access" in resp.data
    assert resp.data["user"]["email"] == "doclogin@test.local"
    assert UserSession.objects.filter(user=user).count() == 1
    assert AuditLog.objects.filter(actor=user, action="AUTH_LOGIN_SUCCESS").exists()


def test_brute_force_lockout_and_admin_unlock(api_client, auth_client_for, user_factory, hospital):
    user = user_factory(role=UserRole.NURSE, hosp=hospital, email="lockme@test.local", password="RealPass@2026!")
    for _ in range(5):
        resp = api_client.post(
            "/api/v1/auth/login/",
            {"email": "lockme@test.local", "password": "WrongPassword!"},
            format="json",
        )
        assert resp.status_code == status.HTTP_401_UNAUTHORIZED

    user.refresh_from_db()
    assert user.is_locked is True
    assert SecurityAlert.objects.filter(user=user, alert_type="BRUTE_FORCE_LOCKOUT").exists()

    # Even right password is blocked while locked
    locked_resp = api_client.post(
        "/api/v1/auth/login/",
        {"email": "lockme@test.local", "password": "RealPass@2026!"},
        format="json",
    )
    assert locked_resp.status_code == status.HTTP_423_LOCKED

    # Admin unlocks account
    admin_client = auth_client_for(UserRole.HOSPITAL_ADMIN, hospital)
    unlock_resp = admin_client.post(f"/api/v1/auth/users/{user.id}/unlock/")
    assert unlock_resp.status_code == status.HTTP_200_OK
    user.refresh_from_db()
    assert user.is_locked is False

    # Login now succeeds
    ok_resp = api_client.post(
        "/api/v1/auth/login/",
        {"email": "lockme@test.local", "password": "RealPass@2026!"},
        format="json",
    )
    assert ok_resp.status_code == status.HTTP_200_OK


def test_mfa_totp_setup_verify_and_login_enforcement(api_client, user_factory, hospital):
    user = user_factory(role=UserRole.DOCTOR, hosp=hospital, email="mfa@test.local", password="MfaPass@2026!")
    api_client.force_authenticate(user=user)

    gen = api_client.post("/api/v1/auth/mfa/", {"action": "generate"}, format="json")
    assert gen.status_code == status.HTTP_200_OK
    secret = gen.data["secret_hex"]
    code = _totp_code(secret)

    ver = api_client.post("/api/v1/auth/mfa/", {"action": "verify", "code": code}, format="json")
    assert ver.status_code == status.HTTP_200_OK
    assert ver.data["mfa_enabled"] is True

    # Logout auth and verify login requires MFA code
    anon = api_client.__class__()
    no_mfa = anon.post("/api/v1/auth/login/", {"email": "mfa@test.local", "password": "MfaPass@2026!"}, format="json")
    assert no_mfa.status_code == status.HTTP_401_UNAUTHORIZED
    assert no_mfa.data["mfa_required"] is True

    with_mfa = anon.post(
        "/api/v1/auth/login/",
        {"email": "mfa@test.local", "password": "MfaPass@2026!", "mfa_code": _totp_code(secret)},
        format="json",
    )
    assert with_mfa.status_code == status.HTTP_200_OK


def test_change_password_and_logout_blacklist(api_client, user_factory, hospital):
    user = user_factory(role=UserRole.RECEPTIONIST, hosp=hospital, email="pw@test.local", password="OldPass@2026!")
    login_res = api_client.post(
        "/api/v1/auth/login/",
        {"email": "pw@test.local", "password": "OldPass@2026!"},
        format="json",
    )
    access = login_res.data["access"]
    refresh = login_res.data["refresh"]
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")

    bad_pw = api_client.post(
        "/api/v1/auth/change-password/",
        {"current_password": "Wrong", "new_password": "NewStrongPass@2026!"},
        format="json",
    )
    assert bad_pw.status_code == status.HTTP_400_BAD_REQUEST

    good_pw = api_client.post(
        "/api/v1/auth/change-password/",
        {"current_password": "OldPass@2026!", "new_password": "NewStrongPass@2026!"},
        format="json",
    )
    assert good_pw.status_code == status.HTTP_200_OK

    logout_res = api_client.post("/api/v1/auth/logout/", {"refresh": refresh}, format="json")
    assert logout_res.status_code == status.HTTP_200_OK


def test_me_endpoint_get_and_patch(auth_client_for, hospital):
    client = auth_client_for(UserRole.DOCTOR, hospital)
    res = client.get("/api/v1/auth/me/")
    assert res.status_code == status.HTTP_200_OK
    patch = client.patch("/api/v1/auth/me/", {"phone": "+91-9000011111"}, format="json")
    assert patch.status_code == status.HTTP_200_OK
    assert patch.data["phone"] == "+91-9000011111"


def test_fernet_encryption_decryption_and_masking():
    raw = "AADHAAR-9876-5432-1098"
    token = encrypt_value(raw)
    assert token.startswith("enc::")
    assert raw not in token
    assert decrypt_value(token) == raw
    assert encrypt_value(token) == token  # Idempotent
    assert mask_sensitive(token, keep_last=4).endswith("1098")
    assert "*" in mask_sensitive(token, keep_last=4)


def test_file_upload_validator_blocks_unsafe_extensions_and_oversize():
    bad_ext = SimpleUploadedFile("malware.exe", b"MZ...", content_type="application/octet-stream")
    with pytest.raises(ValidationError):
        validate_uploaded_file(bad_ext)

    good_pdf = SimpleUploadedFile("report.pdf", b"%PDF-1.4\n...", content_type="application/pdf")
    validate_uploaded_file(good_pdf)

    oversized = SimpleUploadedFile("huge.pdf", b"x" * (11 * 1024 * 1024), content_type="application/pdf")
    with pytest.raises(ValidationError):
        validate_uploaded_file(oversized)


def test_security_headers_middleware_attached(api_client):
    resp = api_client.get("/health/")
    assert resp.status_code == 200
    assert "X-Request-ID" in resp.headers
    assert resp.headers["X-Content-Type-Options"] == "nosniff"
    assert resp.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"


@pytest.mark.parametrize(
    "role,expected_status",
    [
        (UserRole.SUPER_ADMIN, status.HTTP_200_OK),
        (UserRole.HOSPITAL_ADMIN, status.HTTP_200_OK),
        (UserRole.DOCTOR, status.HTTP_403_FORBIDDEN),
        (UserRole.NURSE, status.HTTP_403_FORBIDDEN),
        (UserRole.RECEPTIONIST, status.HTTP_403_FORBIDDEN),
        (UserRole.PHARMACIST, status.HTTP_403_FORBIDDEN),
        (UserRole.LAB_TECH, status.HTTP_403_FORBIDDEN),
        (UserRole.ACCOUNTANT, status.HTTP_403_FORBIDDEN),
        (UserRole.HR_MANAGER, status.HTTP_403_FORBIDDEN),
        (UserRole.PATIENT, status.HTTP_403_FORBIDDEN),
    ],
)
def test_rbac_admin_user_directory_across_all_10_roles(auth_client_for, hospital, role, expected_status):
    client = auth_client_for(role, hospital)
    resp = client.get("/api/v1/auth/users/")
    assert resp.status_code == expected_status


@pytest.mark.parametrize(
    "role,expected_status",
    [
        (UserRole.SUPER_ADMIN, status.HTTP_200_OK),
        (UserRole.HOSPITAL_ADMIN, status.HTTP_200_OK),
        (UserRole.DOCTOR, status.HTTP_403_FORBIDDEN),
        (UserRole.NURSE, status.HTTP_403_FORBIDDEN),
        (UserRole.PATIENT, status.HTTP_403_FORBIDDEN),
    ],
)
def test_rbac_audit_logs_and_security_alerts(auth_client_for, hospital, role, expected_status):
    client = auth_client_for(role, hospital)
    assert client.get("/api/v1/audit/logs/").status_code == expected_status
    assert client.get("/api/v1/audit/security-alerts/").status_code == expected_status


def test_hospital_admin_cannot_escalate_to_super_admin(auth_client_for, hospital):
    admin_client = auth_client_for(UserRole.HOSPITAL_ADMIN, hospital)
    resp = admin_client.post(
        "/api/v1/auth/users/",
        {
            "email": "sneaky@test.local",
            "password": "SneakyPass@2026!",
            "first_name": "Sneaky",
            "last_name": "Admin",
            "role": UserRole.SUPER_ADMIN,
        },
        format="json",
    )
    assert resp.status_code == status.HTTP_201_CREATED
    assert resp.data["role"] != UserRole.SUPER_ADMIN
    assert str(resp.data["hospital"]) == str(hospital.id)


def test_security_alert_resolve_and_summary(auth_client_for, hospital, doctor_user):
    alert = SecurityAlert.objects.create(
        hospital=hospital,
        alert_type="ANOMALOUS_EXPORT",
        severity="HIGH",
        user=doctor_user,
        description="Unusual export volume",
    )
    admin_client = auth_client_for(UserRole.HOSPITAL_ADMIN, hospital)
    summary = admin_client.get("/api/v1/audit/security-alerts/summary/")
    assert summary.status_code == 200
    assert summary.data["unresolved_alerts"] >= 1

    resolve = admin_client.post(f"/api/v1/audit/security-alerts/{alert.id}/resolve/")
    assert resolve.status_code == 200
    assert resolve.data["is_resolved"] is True


def test_role_permission_policy_crud(auth_client_for, hospital):
    super_client = auth_client_for(UserRole.SUPER_ADMIN, hospital)
    res = super_client.post(
        "/api/v1/auth/policies/",
        {"role": UserRole.NURSE, "module_name": "emr", "can_view": True, "can_create": True},
        format="json",
    )
    assert res.status_code == 201
    assert RolePermissionPolicy.objects.filter(role=UserRole.NURSE, module_name="emr").exists()


def test_sql_injection_payload_safely_handled_in_search(auth_client_for, hospital, patient):
    client = auth_client_for(UserRole.DOCTOR, hospital)
    resp = client.get("/api/v1/patients/patients/", {"search": "'; DROP TABLE medicore_patients; --"})
    assert resp.status_code == 200
    assert resp.data["count"] == 0
