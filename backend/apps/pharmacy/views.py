"""ViewSets for Pharmacy inventory, batch management, prescriptions, and dispensing."""
from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

from common.exceptions import BusinessRuleViolation
from common.mixins import HospitalTenantQuerysetMixin
from common.permissions import (
    PHARMACY_ROLES,
    ROLE_HOSPITAL_ADMIN,
    ROLE_PATIENT,
    ROLE_PHARMACIST,
    ROLE_SUPER_ADMIN,
)
from django.db import transaction
from django.db.models import F
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.pharmacy.drug_formulary_service import build_formulary_audit_report
from apps.pharmacy.models import (
    Medicine,
    MedicineBatch,
    PharmacyDispense,
    Prescription,
    PrescriptionItem,
    PrescriptionStatus,
)
from apps.pharmacy.serializers import (
    DispenseActionSerializer,
    MedicineBatchSerializer,
    MedicineSerializer,
    PharmacyDispenseSerializer,
    PrescriptionItemSerializer,
    PrescriptionSerializer,
)
from apps.pharmacy.services import check_prescription_safety


class MedicineViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """CRUD and stock alerting for medicines."""

    queryset = Medicine.objects.select_related("hospital").all()
    serializer_class = MedicineSerializer
    allowed_roles = {ROLE_SUPER_ADMIN, ROLE_HOSPITAL_ADMIN, ROLE_PHARMACIST}
    read_roles = PHARMACY_ROLES
    search_fields = ["sku", "name", "generic_name", "category", "manufacturer"]
    filterset_fields = ["category", "dosage_form", "requires_prescription", "hospital"]
    ordering_fields = ["name", "current_stock", "unit_price", "created_at"]

    @action(detail=False, methods=["get"])
    def low_stock(self, request):
        """Return medicines whose current_stock is at or below reorder_level."""
        qs = self.get_queryset().filter(current_stock__lte=F("reorder_level")).order_by("current_stock", "name")
        page = self.paginate_queryset(qs)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(qs, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=["get"])
    def expiring_soon(self, request):
        """Return medicines with active stock batches expiring within N days (default 30)."""
        try:
            days = int(request.query_params.get("days", 30))
        except (TypeError, ValueError) as exc:
            raise BusinessRuleViolation("Query parameter 'days' must be an integer.") from exc
        if days < 0:
            raise BusinessRuleViolation("Query parameter 'days' cannot be negative.")

        today = timezone.localdate()
        cutoff = today + timedelta(days=days)
        qs = (
            self.get_queryset()
            .filter(
                batches__is_active=True,
                batches__quantity_remaining__gt=0,
                batches__expiry_date__gte=today,
                batches__expiry_date__lte=cutoff,
            )
            .distinct()
            .order_by("name")
        )
        page = self.paginate_queryset(qs)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(qs, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=["get"], url_path="formulary-audit")
    def formulary_audit(self, request):
        """Return category stock valuation, zero-stock items, and expiry horizon bands."""
        hospital_id = self.get_hospital_id()
        return Response(build_formulary_audit_report(hospital_id=hospital_id))


class MedicineBatchViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """CRUD for medicine stock batches with automatic medicine stock synchronization."""

    queryset = MedicineBatch.objects.select_related("medicine", "hospital").all()
    serializer_class = MedicineBatchSerializer
    allowed_roles = {ROLE_SUPER_ADMIN, ROLE_HOSPITAL_ADMIN, ROLE_PHARMACIST}
    read_roles = PHARMACY_ROLES
    search_fields = ["batch_number", "supplier_name", "medicine__name", "medicine__sku"]
    filterset_fields = ["medicine", "expiry_date", "hospital"]
    ordering_fields = ["expiry_date", "quantity_remaining", "created_at"]

    def perform_destroy(self, instance):
        if hasattr(instance, "is_active"):
            instance.is_active = False
            instance.save(update_fields=["is_active", "updated_at"])
        else:
            instance.delete()


class PrescriptionViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """Prescription management and transactional medication dispensing."""

    queryset = (
        Prescription.objects.select_related("patient", "doctor", "opd_visit", "ipd_admission", "hospital")
        .prefetch_related("items__medicine")
        .all()
    )
    serializer_class = PrescriptionSerializer
    allowed_roles = PHARMACY_ROLES
    read_roles = PHARMACY_ROLES | {ROLE_PATIENT}
    search_fields = ["prescription_number", "notes"]
    filterset_fields = ["status", "patient", "doctor", "opd_visit", "ipd_admission", "hospital"]
    ordering_fields = ["prescribed_at", "created_at", "status"]

    def get_permissions(self):
        if self.action == "dispense":
            self.allowed_roles = {ROLE_SUPER_ADMIN, ROLE_HOSPITAL_ADMIN, ROLE_PHARMACIST}
        else:
            self.allowed_roles = PHARMACY_ROLES
        return super().get_permissions()

    @action(detail=True, methods=["post"])
    def dispense(self, request, pk=None):
        """Transactionally dispense prescribed medications, deducting stock and oldest non-expired batches."""
        input_serializer = DispenseActionSerializer(data=request.data or {})
        input_serializer.is_valid(raise_exception=True)
        requested_items = input_serializer.validated_data.get("items")
        counseling_notes = input_serializer.validated_data.get("counseling_notes", "")

        today = timezone.localdate()

        with transaction.atomic():
            prescription = (
                Prescription.objects.select_for_update()
                .filter(pk=self.get_object().pk)
                .first()
            )
            if prescription is None:
                raise BusinessRuleViolation("Prescription not found.")
            if prescription.status == PrescriptionStatus.CANCELLED:
                raise BusinessRuleViolation("Cannot dispense a cancelled prescription.")
            if prescription.status == PrescriptionStatus.DISPENSED:
                raise BusinessRuleViolation("Prescription has already been fully dispensed.")

            all_items = list(
                PrescriptionItem.objects.select_for_update()
                .select_related("medicine")
                .filter(prescription=prescription, is_active=True)
            )
            if not all_items:
                raise BusinessRuleViolation("Prescription contains no active items to dispense.")

            items_by_id = {item.id: item for item in all_items}
            dispense_plan: list[tuple[PrescriptionItem, int]] = []

            if requested_items:
                for entry in requested_items:
                    item_id = entry["prescription_item_id"]
                    qty = entry["quantity"]
                    item = items_by_id.get(item_id)
                    if item is None:
                        raise BusinessRuleViolation(
                            f"Prescription item {item_id} does not belong to this prescription."
                        )
                    remaining = item.quantity_prescribed - item.quantity_dispensed
                    if qty > remaining:
                        raise BusinessRuleViolation(
                            f"Requested quantity ({qty}) exceeds remaining quantity ({remaining}) for {item.medicine.name}."
                        )
                    dispense_plan.append((item, qty))
            else:
                for item in all_items:
                    remaining = item.quantity_prescribed - item.quantity_dispensed
                    if remaining > 0:
                        dispense_plan.append((item, remaining))

            if not dispense_plan:
                raise BusinessRuleViolation("No remaining quantities to dispense on this prescription.")

            total_amount = Decimal("0.00")

            for item, qty in dispense_plan:
                medicine = Medicine.objects.select_for_update().get(pk=item.medicine_id)
                if medicine.current_stock < qty:
                    raise BusinessRuleViolation(
                        f"Insufficient stock for {medicine.name}: available {medicine.current_stock}, requested {qty}."
                    )

                has_any_batches = MedicineBatch.objects.filter(
                    medicine=medicine, is_active=True
                ).exists()
                if has_any_batches:
                    valid_batches = list(
                        MedicineBatch.objects.select_for_update()
                        .filter(
                            medicine=medicine,
                            is_active=True,
                            quantity_remaining__gt=0,
                            expiry_date__gte=today,
                        )
                        .order_by("expiry_date", "created_at")
                    )
                    non_expired_stock = sum(b.quantity_remaining for b in valid_batches)
                    if non_expired_stock < qty:
                        raise BusinessRuleViolation(
                            f"Insufficient non-expired batch stock for {medicine.name}: "
                            f"available {non_expired_stock}, requested {qty}."
                        )

                    remaining_to_deduct = qty
                    for batch in valid_batches:
                        if remaining_to_deduct <= 0:
                            break
                        take = min(batch.quantity_remaining, remaining_to_deduct)
                        batch.quantity_remaining -= take
                        batch.save()
                        remaining_to_deduct -= take
                else:
                    medicine.current_stock -= qty
                    medicine.save(update_fields=["current_stock", "updated_at"])

                item.quantity_dispensed += qty
                item.save(update_fields=["quantity_dispensed", "updated_at"])
                total_amount += Decimal(qty) * medicine.unit_price

            dispense_record = PharmacyDispense.objects.create(
                hospital=prescription.hospital,
                prescription=prescription,
                dispensed_by=request.user,
                total_amount=total_amount,
                counseling_notes=counseling_notes,
            )

            refreshed_items = PrescriptionItem.objects.filter(
                prescription=prescription, is_active=True
            )
            if all(i.quantity_dispensed >= i.quantity_prescribed for i in refreshed_items):
                prescription.status = PrescriptionStatus.DISPENSED
            else:
                prescription.status = PrescriptionStatus.PARTIALLY_DISPENSED
            prescription.save(update_fields=["status", "updated_at"])

        prescription.refresh_from_db()
        return Response(
            {
                "dispense": PharmacyDispenseSerializer(dispense_record).data,
                "prescription": PrescriptionSerializer(prescription).data,
            },
            status=status.HTTP_200_OK,
        )

    @action(detail=True, methods=["get"])
    def safety_check(self, request, pk=None):
        """Cross-check prescription medicines against patient allergies and interaction warnings."""
        prescription = self.get_object()
        return Response(check_prescription_safety(prescription))


class PrescriptionItemViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """CRUD for prescription items scoped to hospital and patient."""

    queryset = PrescriptionItem.objects.select_related(
        "prescription", "prescription__patient", "medicine", "hospital"
    ).all()
    serializer_class = PrescriptionItemSerializer
    allowed_roles = PHARMACY_ROLES
    read_roles = PHARMACY_ROLES | {ROLE_PATIENT}
    filterset_fields = ["prescription", "medicine", "hospital"]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.role == ROLE_PATIENT and not (user.role == ROLE_SUPER_ADMIN or user.is_superuser):
            qs = qs.filter(prescription__patient__user=user)
        return qs


class PharmacyDispenseViewSet(HospitalTenantQuerysetMixin, viewsets.ReadOnlyModelViewSet):
    """Read-only view of pharmacy dispensing records."""

    queryset = PharmacyDispense.objects.select_related(
        "prescription", "prescription__patient", "dispensed_by", "hospital"
    ).all()
    serializer_class = PharmacyDispenseSerializer
    allowed_roles = {ROLE_SUPER_ADMIN, ROLE_HOSPITAL_ADMIN, ROLE_PHARMACIST}
    read_roles = PHARMACY_ROLES | {ROLE_PATIENT}
    search_fields = ["prescription__prescription_number", "counseling_notes"]
    filterset_fields = ["prescription", "dispensed_by", "hospital"]
    ordering_fields = ["dispensed_at", "total_amount", "created_at"]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.role == ROLE_PATIENT and not (user.role == ROLE_SUPER_ADMIN or user.is_superuser):
            qs = qs.filter(prescription__patient__user=user)
        return qs
