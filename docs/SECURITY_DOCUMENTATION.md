# MediCore – Security & Healthcare Privacy Documentation

## 1. Security Controls Implemented
- **Authentication**: JWT Bearer access tokens (`8h`) with rotating & blacklisted refresh tokens (`7d`), backed by `UserSession` tracking (`jti`, IP, User-Agent).
- **Password Hashing**: `BCryptSHA256PasswordHasher` (primary) with Django password strength validators (min length 8, common password, numeric, similarity checks).
- **Multi-Factor Authentication (MFA)**: RFC 6238 HMAC-SHA1 6-digit TOTP setup, verification, and login enforcement (`apps.accounts.views.MFASetupView`).
- **Brute-Force Protection & Threat Monitoring**: Accounts lock for 15 minutes after 5 failed login attempts, generating a `CRITICAL` `SecurityAlert` (`BRUTE_FORCE_LOCKOUT`) and `AuditLog` (`AUTH_LOGIN_FAILED`), unlockable only by Hospital/Super Admins.
- **Role-Based Access Control (RBAC)**: Strict enforcement across 10 canonical roles (`super_admin`, `hospital_admin`, `doctor`, `nurse`, `receptionist`, `pharmacist`, `lab_tech`, `accountant`, `hr_manager`, `patient`) plus `HospitalTenantQuerysetMixin` enforcing multi-hospital isolation and patient-own-record isolation.
- **Field-Level Encryption**: Fernet symmetric encryption (`AES-128-CBC + HMAC-SHA256` via `cryptography.fernet`) protecting `Patient.national_id_encrypted`, `User.mfa_secret_encrypted`, and `StaffProfile.bank_account_encrypted`, exposed in API responses only as masked values.
- **Upload Security**: Extension allowlist (`.pdf`, `.png`, `.jpg`, `.jpeg`, `.txt`, `.csv`, `.json`), path-traversal rejection, and 10 MB size limit via `common.validators.validate_uploaded_file`.
- **SQL Injection, CSRF, XSS & Headers**: Parameterized Django ORM queries throughout; `SecurityHeadersMiddleware` injects `X-Request-ID`, `X-Content-Type-Options: nosniff`, `Referrer-Policy`, and `Permissions-Policy`; production settings enable HSTS, secure cookies, and SSL redirect.
- **Audit Logging**: `RequestAuditMiddleware` records mutating API requests (`POST`/`PUT`/`PATCH`/`DELETE`) with actor, hospital, path, status, IP, and timestamp.
- **Database Backups**: `python manage.py backup_db` creates timestamped SQLite/PostgreSQL backups with SHA-256 checksum manifests.

## 2. Healthcare Regulatory & Privacy Considerations
MediCore uses **100% synthetic patient records** in development and testing. When deploying into regulated production healthcare environments (e.g., HIPAA in the US, DISHA/ABDM in India, GDPR in the EU), operators must additionally provision TLS termination, encrypted database volumes, KMS-managed `FIELD_ENCRYPTION_KEY`, Business Associate Agreements (BAAs), and external penetration testing before claiming formal regulatory compliance.
