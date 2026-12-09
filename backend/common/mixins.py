"""Reusable ViewSet mixins for multi-hospital scoping, soft deletion, and audit trails."""
from __future__ import annotations

from rest_framework import status
from rest_framework.response import Response

from common.permissions import ROLE_PATIENT, ROLE_SUPER_ADMIN, RoleBasedPermission


class HospitalTenantQuerysetMixin:
    """Automatically scopes querysets and object creation to the authenticated user's hospital."""

    permission_classes = [RoleBasedPermission]

    def get_hospital_id(self):
        user = self.request.user
        if user.role == ROLE_SUPER_ADMIN or user.is_superuser:
            return self.request.query_params.get("hospital") or self.request.data.get("hospital") or user.hospital_id
        return user.hospital_id

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if not user or not user.is_authenticated:
            return qs.none()
        model = qs.model
        has_hospital = any(f.name == "hospital" for f in model._meta.fields)
        if not (user.role == ROLE_SUPER_ADMIN or user.is_superuser):
            if has_hospital and user.hospital_id:
                qs = qs.filter(hospital_id=user.hospital_id)
            elif has_hospital:
                return qs.none()
            if user.role == ROLE_PATIENT:
                if any(f.name == "patient" for f in model._meta.fields):
                    qs = qs.filter(patient__user=user)
                elif model._meta.model_name == "patient":
                    qs = qs.filter(user=user)
                elif any(f.name == "recipient" for f in model._meta.fields):
                    qs = qs.filter(recipient=user)
        else:
            hospital_param = self.request.query_params.get("hospital")
            if hospital_param and has_hospital:
                qs = qs.filter(hospital_id=hospital_param)
        if any(f.name == "is_active" for f in model._meta.fields):
            include_inactive = self.request.query_params.get("include_inactive") == "true"
            if not include_inactive:
                qs = qs.filter(is_active=True)
        return qs

    def perform_create(self, serializer):
        model = serializer.Meta.model
        has_hospital = any(f.name == "hospital" for f in model._meta.fields)
        kwargs = {}
        if has_hospital and "hospital" not in serializer.validated_data:
            hospital_id = self.get_hospital_id()
            if hospital_id:
                kwargs["hospital_id"] = hospital_id
        serializer.save(**kwargs)

    def perform_destroy(self, instance):
        if hasattr(instance, "is_active"):
            instance.is_active = False
            instance.save(update_fields=["is_active", "updated_at"])
        else:
            instance.delete()

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        self.perform_destroy(instance)
        return Response(status=status.HTTP_204_NO_CONTENT)
