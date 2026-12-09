"""Role-based access control (RBAC) and multi-hospital tenant permissions."""
from __future__ import annotations

from rest_framework.permissions import SAFE_METHODS, BasePermission

ROLE_SUPER_ADMIN = "super_admin"
ROLE_HOSPITAL_ADMIN = "hospital_admin"
ROLE_DOCTOR = "doctor"
ROLE_NURSE = "nurse"
ROLE_RECEPTIONIST = "receptionist"
ROLE_PHARMACIST = "pharmacist"
ROLE_LAB_TECH = "lab_tech"
ROLE_ACCOUNTANT = "accountant"
ROLE_HR_MANAGER = "hr_manager"
ROLE_PATIENT = "patient"

ADMIN_ROLES = {ROLE_SUPER_ADMIN, ROLE_HOSPITAL_ADMIN}
CLINICAL_ROLES = {ROLE_SUPER_ADMIN, ROLE_HOSPITAL_ADMIN, ROLE_DOCTOR, ROLE_NURSE}
FRONT_DESK_ROLES = {ROLE_SUPER_ADMIN, ROLE_HOSPITAL_ADMIN, ROLE_RECEPTIONIST, ROLE_DOCTOR, ROLE_NURSE}
PHARMACY_ROLES = {ROLE_SUPER_ADMIN, ROLE_HOSPITAL_ADMIN, ROLE_PHARMACIST, ROLE_DOCTOR, ROLE_NURSE}
LAB_RADIOLOGY_ROLES = {ROLE_SUPER_ADMIN, ROLE_HOSPITAL_ADMIN, ROLE_LAB_TECH, ROLE_DOCTOR, ROLE_NURSE}
FINANCE_ROLES = {ROLE_SUPER_ADMIN, ROLE_HOSPITAL_ADMIN, ROLE_ACCOUNTANT, ROLE_RECEPTIONIST}
HR_ROLES = {ROLE_SUPER_ADMIN, ROLE_HOSPITAL_ADMIN, ROLE_HR_MANAGER}
INVENTORY_ROLES = {ROLE_SUPER_ADMIN, ROLE_HOSPITAL_ADMIN, ROLE_PHARMACIST, ROLE_ACCOUNTANT, ROLE_HR_MANAGER}


def user_has_role(user, allowed_roles: set[str]) -> bool:
    if not user or not user.is_authenticated:
        return False
    if getattr(user, "is_superuser", False) or getattr(user, "role", None) == ROLE_SUPER_ADMIN:
        return True
    return getattr(user, "role", None) in allowed_roles


class RoleBasedPermission(BasePermission):
    """Generic view-level RBAC permission checking `allowed_roles` and `read_roles`."""

    def has_permission(self, request, view) -> bool:
        if not request.user or not request.user.is_authenticated:
            return False
        if getattr(request.user, "is_superuser", False) or request.user.role == ROLE_SUPER_ADMIN:
            return True
        if request.method in SAFE_METHODS:
            read_roles = getattr(view, "read_roles", None)
            if read_roles is not None:
                return request.user.role in read_roles
        allowed_roles = getattr(view, "allowed_roles", None)
        if allowed_roles is None:
            return True
        return request.user.role in allowed_roles

    def has_object_permission(self, request, view, obj) -> bool:
        if getattr(request.user, "is_superuser", False) or request.user.role == ROLE_SUPER_ADMIN:
            return True
        obj_hospital_id = getattr(obj, "hospital_id", None)
        user_hospital_id = getattr(request.user, "hospital_id", None)
        if obj_hospital_id and user_hospital_id and obj_hospital_id != user_hospital_id:
            return False
        if request.user.role == ROLE_PATIENT:
            # Patients can only access records tied to their own patient profile or user
            patient = getattr(obj, "patient", None)
            if hasattr(obj, "user_id") and obj.user_id == request.user.id:
                return True
            if patient and getattr(patient, "user_id", None) == request.user.id:
                return True
            if getattr(obj, "recipient_id", None) == request.user.id:
                return True
            return False
        return True


class IsSuperAdmin(BasePermission):
    def has_permission(self, request, view) -> bool:
        return bool(
            request.user
            and request.user.is_authenticated
            and (request.user.is_superuser or request.user.role == ROLE_SUPER_ADMIN)
        )


class IsHospitalAdminOrAbove(BasePermission):
    def has_permission(self, request, view) -> bool:
        return user_has_role(request.user, ADMIN_ROLES)


class IsClinicalStaff(BasePermission):
    def has_permission(self, request, view) -> bool:
        return user_has_role(request.user, CLINICAL_ROLES)
