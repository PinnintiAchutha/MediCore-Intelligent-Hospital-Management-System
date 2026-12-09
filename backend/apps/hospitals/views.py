"""ViewSets for Multi-Hospital, Department, and System Configuration APIs."""
from __future__ import annotations

from common.mixins import HospitalTenantQuerysetMixin
from common.permissions import (
    ADMIN_ROLES,
    ROLE_HOSPITAL_ADMIN,
    ROLE_SUPER_ADMIN,
    RoleBasedPermission,
)
from django.db.models import Q
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.hospitals.models import Department, Hospital, SystemConfiguration
from apps.hospitals.serializers import (
    DepartmentSerializer,
    HospitalSerializer,
    SystemConfigurationSerializer,
)


class HospitalViewSet(viewsets.ModelViewSet):
    """CRUD and network summary for hospitals."""

    queryset = Hospital.objects.filter(is_active=True)
    serializer_class = HospitalSerializer
    permission_classes = [RoleBasedPermission]
    allowed_roles = {ROLE_SUPER_ADMIN}
    read_roles = None  # Authenticated users can read their own hospital
    search_fields = ["code", "name", "city", "license_number"]
    filterset_fields = ["hospital_type", "city", "emergency_24x7"]
    ordering_fields = ["name", "bed_capacity", "created_at"]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.is_superuser or user.role == ROLE_SUPER_ADMIN:
            return qs
        if user.hospital_id:
            return qs.filter(id=user.hospital_id)
        return qs.none()

    def get_permissions(self):
        if self.action in {"update", "partial_update"}:
            self.allowed_roles = {ROLE_SUPER_ADMIN, ROLE_HOSPITAL_ADMIN}
        elif self.action in {"list", "retrieve", "overview"}:
            self.allowed_roles = None
        else:
            self.allowed_roles = {ROLE_SUPER_ADMIN}
        return super().get_permissions()

    @action(detail=True, methods=["get"])
    def overview(self, request, pk=None):
        hospital = self.get_object()
        return Response(
            {
                "hospital_id": str(hospital.id),
                "code": hospital.code,
                "name": hospital.name,
                "bed_capacity": hospital.bed_capacity,
                "icu_capacity": hospital.icu_capacity,
                "departments": hospital.hospitals_department_records.filter(is_active=True).count(),
            }
        )


class DepartmentViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """Department management scoped to the active hospital."""

    queryset = Department.objects.select_related("hospital").all()
    serializer_class = DepartmentSerializer
    allowed_roles = ADMIN_ROLES
    read_roles = None
    search_fields = ["code", "name", "head_name"]
    filterset_fields = ["department_type", "hospital"]
    ordering_fields = ["name", "code", "created_at"]


class SystemConfigurationViewSet(viewsets.ModelViewSet):
    """Global and per-hospital runtime configuration management."""

    queryset = SystemConfiguration.objects.filter(is_active=True)
    serializer_class = SystemConfigurationSerializer
    permission_classes = [RoleBasedPermission]
    allowed_roles = ADMIN_ROLES
    read_roles = ADMIN_ROLES
    search_fields = ["key", "description"]
    filterset_fields = ["category", "hospital"]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.is_superuser or user.role == ROLE_SUPER_ADMIN:
            return qs
        return qs.filter(Q(hospital_id=user.hospital_id) | Q(hospital__isnull=True))

    def perform_create(self, serializer):
        user = self.request.user
        if user.role != ROLE_SUPER_ADMIN and not user.is_superuser:
            serializer.save(hospital_id=user.hospital_id)
        else:
            serializer.save()
