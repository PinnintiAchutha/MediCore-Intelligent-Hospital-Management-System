"""Custom User, Session, and Role Permission Policy models."""
from __future__ import annotations

import uuid

from common.encryption import decrypt_value, encrypt_value
from common.models import TimeStampedModel
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.utils import timezone


class UserRole(models.TextChoices):
    SUPER_ADMIN = "super_admin", "Super Admin"
    HOSPITAL_ADMIN = "hospital_admin", "Hospital Admin"
    DOCTOR = "doctor", "Doctor"
    NURSE = "nurse", "Nurse"
    RECEPTIONIST = "receptionist", "Receptionist"
    PHARMACIST = "pharmacist", "Pharmacist"
    LAB_TECH = "lab_tech", "Lab Technician"
    ACCOUNTANT = "accountant", "Accountant"
    HR_MANAGER = "hr_manager", "HR Manager"
    PATIENT = "patient", "Patient"


class MediCoreUserManager(BaseUserManager):
    """Custom manager using email as the primary identifier alongside username."""

    use_in_migrations = True

    def _create_user(self, email: str, password: str | None, **extra_fields):
        if not email:
            raise ValueError("Email address is required.")
        email = self.normalize_email(email)
        username = extra_fields.pop("username", None) or email.split("@")[0] + "_" + uuid.uuid4().hex[:6]
        user = self.model(email=email, username=username, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email: str, password: str | None = None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email: str, password: str, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("role", UserRole.SUPER_ADMIN)
        return self._create_user(email, password, **extra_fields)


class User(AbstractUser):
    """Enterprise healthcare user with hospital tenancy, RBAC role, and brute-force protection."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True, db_index=True)
    role = models.CharField(
        max_length=32,
        choices=UserRole.choices,
        default=UserRole.PATIENT,
        db_index=True,
    )
    hospital = models.ForeignKey(
        "hospitals.Hospital",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="users",
    )
    phone = models.CharField(max_length=32, blank=True)
    employee_id = models.CharField(max_length=40, blank=True, db_index=True)
    mfa_enabled = models.BooleanField(default=False)
    mfa_secret_encrypted = models.TextField(blank=True)
    failed_login_attempts = models.PositiveIntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)
    password_changed_at = models.DateTimeField(default=timezone.now)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["first_name", "last_name"]

    objects = MediCoreUserManager()

    class Meta:
        db_table = "medicore_users"
        ordering = ["email"]

    def __str__(self) -> str:
        return f"{self.get_full_name() or self.email} ({self.role})"

    @property
    def is_locked(self) -> bool:
        return bool(self.locked_until and self.locked_until > timezone.now())

    def set_mfa_secret(self, raw_secret: str) -> None:
        self.mfa_secret_encrypted = encrypt_value(raw_secret)

    def get_mfa_secret(self) -> str:
        return decrypt_value(self.mfa_secret_encrypted)


class UserSession(TimeStampedModel):
    """Tracks issued JWT login sessions for active session audit & revocation."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="sessions")
    jti = models.CharField(max_length=120, db_index=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=255, blank=True)
    last_activity_at = models.DateTimeField(default=timezone.now)
    revoked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "medicore_user_sessions"
        ordering = ["-last_activity_at"]


class RolePermissionPolicy(TimeStampedModel):
    """Configurable per-role module permission matrix stored in DB for auditability."""

    role = models.CharField(max_length=32, choices=UserRole.choices, db_index=True)
    module_name = models.CharField(max_length=64)
    can_view = models.BooleanField(default=True)
    can_create = models.BooleanField(default=False)
    can_update = models.BooleanField(default=False)
    can_delete = models.BooleanField(default=False)

    class Meta:
        db_table = "medicore_role_permission_policies"
        unique_together = [("role", "module_name")]
        ordering = ["role", "module_name"]
