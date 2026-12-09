"""Authentication, MFA, Session, and User Management API views."""
from __future__ import annotations

import hashlib
import hmac
import secrets
import struct
import time
from datetime import timedelta

from common.permissions import ADMIN_ROLES, ROLE_SUPER_ADMIN, RoleBasedPermission
from django.contrib.auth import authenticate
from django.utils import timezone
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import RolePermissionPolicy, User, UserRole, UserSession
from apps.accounts.rbac_matrix import build_effective_rbac_matrix
from apps.accounts.serializers import (
    AdminCreateUserSerializer,
    ChangePasswordSerializer,
    LoginSerializer,
    RegisterSerializer,
    RolePermissionPolicySerializer,
    UserSerializer,
    UserSessionSerializer,
)
from apps.audit.models import AuditLog, SecurityAlert


def _totp_code(secret_hex: str, for_time: int | None = None, interval: int = 30) -> str:
    """RFC 6238 deterministic 6-digit TOTP using HMAC-SHA1 (no external dependency)."""
    ts = int(for_time or time.time()) // interval
    key = bytes.fromhex(secret_hex)
    msg = struct.pack(">Q", ts)
    digest = hmac.new(key, msg, hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    code_int = struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF
    return str(code_int % 1_000_000).zfill(6)


class RegisterView(APIView):
    """Public patient portal self-registration endpoint."""

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        refresh = RefreshToken.for_user(user)
        return Response(
            {
                "user": UserSerializer(user).data,
                "access": str(refresh.access_token),
                "refresh": str(refresh),
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    """JWT login with brute-force lockout, security alerting, and optional TOTP MFA."""

    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    MAX_FAILED_ATTEMPTS = 5
    LOCKOUT_MINUTES = 15

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].lower().strip()
        password = serializer.validated_data["password"]
        mfa_code = serializer.validated_data.get("mfa_code", "").strip()
        ip = request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[0].strip() or request.META.get(
            "REMOTE_ADDR", ""
        )

        existing_user = User.objects.filter(email__iexact=email).first()
        if existing_user and existing_user.is_locked:
            SecurityAlert.objects.create(
                hospital=existing_user.hospital,
                alert_type="ACCOUNT_LOCKED_LOGIN_ATTEMPT",
                severity="HIGH",
                source_ip=ip or None,
                user=existing_user,
                description=f"Login attempted while account {email} is locked.",
            )
            return Response(
                {"error": True, "detail": "Account temporarily locked due to repeated failed attempts."},
                status=status.HTTP_423_LOCKED,
            )

        user = authenticate(request, username=email, password=password)
        if user is None:
            if existing_user:
                existing_user.failed_login_attempts += 1
                if existing_user.failed_login_attempts >= self.MAX_FAILED_ATTEMPTS:
                    existing_user.locked_until = timezone.now() + timedelta(minutes=self.LOCKOUT_MINUTES)
                    SecurityAlert.objects.create(
                        hospital=existing_user.hospital,
                        alert_type="BRUTE_FORCE_LOCKOUT",
                        severity="CRITICAL",
                        source_ip=ip or None,
                        user=existing_user,
                        description=f"Account {email} locked after {existing_user.failed_login_attempts} failed logins.",
                    )
                existing_user.save(update_fields=["failed_login_attempts", "locked_until"])
            AuditLog.objects.create(
                hospital=existing_user.hospital if existing_user else None,
                actor=existing_user,
                action="AUTH_LOGIN_FAILED",
                resource_type="auth",
                method="POST",
                path=request.path,
                status_code=401,
                ip_address=ip or None,
            )
            return Response(
                {"error": True, "detail": "Invalid email or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        if not user.is_active:
            return Response(
                {"error": True, "detail": "User account is deactivated."},
                status=status.HTTP_403_FORBIDDEN,
            )

        if user.mfa_enabled:
            secret = user.get_mfa_secret()
            valid_codes = {_totp_code(secret, int(time.time()) + d) for d in (-30, 0, 30)}
            if not mfa_code or mfa_code not in valid_codes:
                return Response(
                    {"error": True, "mfa_required": True, "detail": "Valid MFA code required."},
                    status=status.HTTP_401_UNAUTHORIZED,
                )

        user.failed_login_attempts = 0
        user.locked_until = None
        user.last_login = timezone.now()
        user.save(update_fields=["failed_login_attempts", "locked_until", "last_login"])

        refresh = RefreshToken.for_user(user)
        refresh["role"] = user.role
        refresh["hospital_id"] = str(user.hospital_id) if user.hospital_id else None

        UserSession.objects.create(
            user=user,
            jti=str(refresh["jti"]),
            ip_address=ip or None,
            user_agent=request.META.get("HTTP_USER_AGENT", "")[:255],
        )
        AuditLog.objects.create(
            hospital=user.hospital,
            actor=user,
            action="AUTH_LOGIN_SUCCESS",
            resource_type="auth",
            method="POST",
            path=request.path,
            status_code=200,
            ip_address=ip or None,
        )

        return Response(
            {
                "user": UserSerializer(user).data,
                "access": str(refresh.access_token),
                "refresh": str(refresh),
            }
        )


class LogoutView(APIView):
    """Blacklist refresh token and revoke session."""

    def post(self, request):
        refresh_token = request.data.get("refresh")
        if refresh_token:
            try:
                token = RefreshToken(refresh_token)
                jti = str(token.get("jti", ""))
                token.blacklist()
                UserSession.objects.filter(user=request.user, jti=jti).update(revoked_at=timezone.now())
            except Exception:
                pass
        return Response({"detail": "Logged out successfully."})


class MeView(APIView):
    """Return or update the authenticated user's profile and MFA settings."""

    def get(self, request):
        return Response(UserSerializer(request.user).data)

    def patch(self, request):
        allowed_fields = {"first_name", "last_name", "phone"}
        for field in allowed_fields:
            if field in request.data:
                setattr(request.user, field, request.data[field])
        request.user.save()
        return Response(UserSerializer(request.user).data)


class ChangePasswordView(APIView):
    """Authenticated password rotation endpoint."""

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if not request.user.check_password(serializer.validated_data["current_password"]):
            return Response(
                {"error": True, "detail": "Current password is incorrect."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        request.user.set_password(serializer.validated_data["new_password"])
        request.user.password_changed_at = timezone.now()
        request.user.save(update_fields=["password", "password_changed_at"])
        return Response({"detail": "Password updated successfully."})


class MFASetupView(APIView):
    """Enable or verify TOTP MFA for the authenticated user."""

    def post(self, request):
        action_type = request.data.get("action", "generate")
        if action_type == "generate":
            raw_secret = secrets.token_hex(20)
            request.user.set_mfa_secret(raw_secret)
            request.user.save(update_fields=["mfa_secret_encrypted"])
            return Response(
                {
                    "secret_hex": raw_secret,
                    "current_sample_code": _totp_code(raw_secret),
                    "detail": "Verify with a valid code to activate MFA.",
                }
            )
        if action_type == "verify":
            code = str(request.data.get("code", "")).strip()
            secret = request.user.get_mfa_secret()
            if not secret:
                return Response({"error": True, "detail": "Generate MFA secret first."}, status=400)
            valid_codes = {_totp_code(secret, int(time.time()) + d) for d in (-30, 0, 30)}
            if code not in valid_codes:
                return Response({"error": True, "detail": "Invalid MFA verification code."}, status=400)
            request.user.mfa_enabled = True
            request.user.save(update_fields=["mfa_enabled"])
            return Response({"mfa_enabled": True, "detail": "MFA enabled successfully."})
        if action_type == "disable":
            request.user.mfa_enabled = False
            request.user.mfa_secret_encrypted = ""
            request.user.save(update_fields=["mfa_enabled", "mfa_secret_encrypted"])
            return Response({"mfa_enabled": False, "detail": "MFA disabled."})
        return Response({"error": True, "detail": "Unsupported MFA action."}, status=400)


class UserViewSet(viewsets.ModelViewSet):
    """Admin user directory and role assignment scoped by hospital."""

    queryset = User.objects.select_related("hospital").all()
    permission_classes = [RoleBasedPermission]
    allowed_roles = ADMIN_ROLES
    read_roles = ADMIN_ROLES
    search_fields = ["email", "first_name", "last_name", "employee_id"]
    filterset_fields = ["role", "hospital", "is_active"]

    def get_serializer_class(self):
        if self.action == "create":
            return AdminCreateUserSerializer
        return UserSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.is_superuser or user.role == ROLE_SUPER_ADMIN:
            return qs
        return qs.filter(hospital_id=user.hospital_id)

    def perform_create(self, serializer):
        user = self.request.user
        if user.role != ROLE_SUPER_ADMIN and not user.is_superuser:
            # Hospital admins cannot create super_admin users or users in other hospitals
            requested_role = serializer.validated_data.get("role", UserRole.PATIENT)
            if requested_role == UserRole.SUPER_ADMIN:
                requested_role = UserRole.HOSPITAL_ADMIN
            serializer.save(hospital_id=user.hospital_id, role=requested_role)
        else:
            serializer.save()

    @action(detail=True, methods=["post"])
    def unlock(self, request, pk=None):
        target = self.get_object()
        target.failed_login_attempts = 0
        target.locked_until = None
        target.save(update_fields=["failed_login_attempts", "locked_until"])
        return Response({"detail": f"User {target.email} unlocked."})


class UserSessionViewSet(viewsets.ReadOnlyModelViewSet):
    """View active sessions for the current user (or all for Super Admin)."""

    queryset = UserSession.objects.select_related("user").all()
    serializer_class = UserSessionSerializer

    def get_queryset(self):
        if self.request.user.role == ROLE_SUPER_ADMIN or self.request.user.is_superuser:
            return super().get_queryset()
        return super().get_queryset().filter(user=self.request.user)


class RolePermissionPolicyViewSet(viewsets.ModelViewSet):
    """Manage DB-backed RBAC policy matrix."""

    queryset = RolePermissionPolicy.objects.all()
    serializer_class = RolePermissionPolicySerializer
    permission_classes = [RoleBasedPermission]
    allowed_roles = {ROLE_SUPER_ADMIN}
    read_roles = ADMIN_ROLES
    filterset_fields = ["role", "module_name"]


class RBACMatrixView(APIView):
    """Export effective 10-role x 22-module capability matrix."""

    def get(self, request):
        if getattr(request.user, "role", "") not in ADMIN_ROLES and not request.user.is_superuser:
            return Response({"error": True, "detail": "Forbidden"}, status=status.HTTP_403_FORBIDDEN)
        return Response(build_effective_rbac_matrix())
