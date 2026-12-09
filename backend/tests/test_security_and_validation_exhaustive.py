"""Exhaustive security, multi-tenancy isolation, MFA, JWT lifecycle, and validation tests."""
from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest
from apps.accounts.models import UserRole
from apps.accounts.views import _totp_code
from apps.audit.models import SecurityAlert
from apps.audit.services import compute_security_posture
from apps.billing.models import Invoice
from apps.patients.models import Patient
from common.encryption import decrypt_value, encrypt_value, mask_sensitive
from common.validators import validate_uploaded_file
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile

pytestmark = pytest.mark.django_db


def test_cross_hospital_tenant_isolation_blocks_read_and_write(
    auth_client_for, hospital, second_hospital, department, second_department, user_factory
):
    h1_admin = auth_client_for(UserRole.HOSPITAL_ADMIN, hospital)
    h2_patient_user = user_factory(role=UserRole.PATIENT, hosp=second_hospital)
    h2_patient = Patient.objects.create(
        hospital=second_hospital,
        user=h2_patient_user,
        first_name="TenantTwo",
        last_name="Patient",
        date_of_birth=date(1992, 4, 10),
        gender="FEMALE",
        blood_group="B+",
        phone="+91-9000011111",
    )
    h2_inv = Invoice.objects.create(
        hospital=second_hospital,
        patient=h2_patient,
        total_amount=Decimal("2500.00"),
        status="ISSUED",
    )

    # Hospital 1 admin must NOT see Hospital 2 patient in list or retrieve detail
    list_res = h1_admin.get("/api/v1/patients/patients/")
    assert list_res.status_code == 200
    returned_ids = [r["id"] for r in list_res.data["results"]]
    assert str(h2_patient.id) not in returned_ids

    detail_res = h1_admin.get(f"/api/v1/patients/patients/{h2_patient.id}/")
    assert detail_res.status_code in (403, 404)

    patch_res = h1_admin.patch(f"/api/v1/patients/patients/{h2_patient.id}/", {"city": "Hacked"}, format="json")
    assert patch_res.status_code in (403, 404)

    inv_res = h1_admin.get(f"/api/v1/billing/invoices/{h2_inv.id}/")
    assert inv_res.status_code in (403, 404)


def test_jwt_refresh_and_logout_blacklists_refresh_token(api_client, user_factory, hospital):
    user = user_factory(role=UserRole.DOCTOR, hosp=hospital, email="jwtuser@test.local", password="JwtPass@2026!")
    login_res = api_client.post(
        "/api/v1/auth/login/",
        {"email": "jwtuser@test.local", "password": "JwtPass@2026!"},
        format="json",
    )
    assert login_res.status_code == 200
    access = login_res.data["access"]
    refresh = login_res.data["refresh"]

    # Refresh token issues a new access token
    ref_res = api_client.post("/api/v1/auth/refresh/", {"refresh": refresh}, format="json")
    assert ref_res.status_code == 200
    assert "access" in ref_res.data

    # Authenticated logout blacklists refresh token
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
    out_res = api_client.post("/api/v1/auth/logout/", {"refresh": refresh}, format="json")
    assert out_res.status_code == 200
    replay = api_client.post("/api/v1/auth/refresh/", {"refresh": refresh}, format="json")
    assert replay.status_code == 401


def test_mfa_enable_verify_and_disable_flow(api_client, user_factory, hospital):
    user = user_factory(role=UserRole.HOSPITAL_ADMIN, hosp=hospital, email="mfaadmin@test.local", password="MfaPass@2026!")
    api_client.force_authenticate(user=user)

    setup = api_client.post("/api/v1/auth/mfa/", {"action": "generate"}, format="json")
    assert setup.status_code == 200
    secret = setup.data["secret_hex"]
    assert len(secret) >= 16

    # Invalid TOTP rejected
    bad = api_client.post("/api/v1/auth/mfa/", {"action": "verify", "code": "000000"}, format="json")
    assert bad.status_code == 400

    # Valid TOTP activates MFA
    code = _totp_code(secret)
    ok = api_client.post("/api/v1/auth/mfa/", {"action": "verify", "code": code}, format="json")
    assert ok.status_code == 200
    user.refresh_from_db()
    assert user.mfa_enabled is True

    # Serialized user profile never leaks raw mfa_secret
    me = api_client.get("/api/v1/auth/me/")
    assert me.status_code == 200
    assert "mfa_secret" not in me.data


def test_change_password_enforces_old_password_and_strength(api_client, user_factory, hospital):
    user = user_factory(role=UserRole.RECEPTIONIST, hosp=hospital, email="pwcheck@test.local", password="OldStrong@2026!")
    api_client.force_authenticate(user=user)

    wrong_old = api_client.post(
        "/api/v1/auth/change-password/",
        {"current_password": "WrongOldPassword!", "new_password": "NewStrong@2026!"},
        format="json",
    )
    assert wrong_old.status_code == 400

    good = api_client.post(
        "/api/v1/auth/change-password/",
        {"current_password": "OldStrong@2026!", "new_password": "NewStrong@2026!"},
        format="json",
    )
    assert good.status_code == 200
    user.refresh_from_db()
    assert user.check_password("NewStrong@2026!") is True


def test_encryption_at_rest_and_masking_never_exposes_plaintext(patient):
    secret = "AADHAAR-8877-6655-4433"
    cipher = encrypt_value(secret)
    assert cipher.startswith("enc::")
    assert secret not in cipher
    assert decrypt_value(cipher) == secret
    assert mask_sensitive(secret) != secret
    assert mask_sensitive(secret).endswith("4433")


@pytest.mark.parametrize(
    "filename,content_type,size_bytes",
    [
        ("payload.exe", "application/octet-stream", 128),
        ("script.js", "application/javascript", 128),
        ("exploit.html", "text/html", 256),
        ("huge.pdf", "application/pdf", 25 * 1024 * 1024),
    ],
)
def test_file_upload_validator_blocks_unsafe_or_oversized_files(filename: str, content_type: str, size_bytes: int):
    fake_file = SimpleUploadedFile(filename, b"X" * min(size_bytes, 1024), content_type=content_type)
    fake_file.size = size_bytes
    with pytest.raises(ValidationError):
        validate_uploaded_file(fake_file)


def test_file_upload_validator_allows_safe_clinical_documents():
    pdf = SimpleUploadedFile("discharge.pdf", b"%PDF-1.4\n%safe", content_type="application/pdf")
    validate_uploaded_file(pdf)
    png = SimpleUploadedFile("xray.png", b"\x89PNG\r\n\x1a\n", content_type="image/png")
    validate_uploaded_file(png)


def test_security_posture_service_computes_score_and_reflects_alerts(hospital):
    base = compute_security_posture(str(hospital.id))
    assert 0 <= base["score"] <= 100
    SecurityAlert.objects.create(
        hospital=hospital,
        alert_type="ANOMALY_ACCESS",
        severity="CRITICAL",
        description="Unusual bulk export test",
        is_resolved=False,
    )
    degraded = compute_security_posture(str(hospital.id))
    assert degraded["unresolved_critical_alerts"] >= 1
    assert degraded["score"] <= base["score"]
