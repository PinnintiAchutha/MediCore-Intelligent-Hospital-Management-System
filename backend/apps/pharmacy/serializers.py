"""Serializers for Pharmacy inventory, batches, prescriptions, and dispensing."""
from __future__ import annotations

from django.utils import timezone
from rest_framework import serializers

from apps.pharmacy.models import (
    Medicine,
    MedicineBatch,
    PharmacyDispense,
    Prescription,
    PrescriptionItem,
)


def _display_name(obj, fallback: str = "") -> str:
    if obj is None:
        return fallback
    full_name = getattr(obj, "full_name", None)
    if full_name:
        return str(full_name)
    get_full_name = getattr(obj, "get_full_name", None)
    if callable(get_full_name):
        name = get_full_name()
        if name:
            return name
    first = getattr(obj, "first_name", "")
    last = getattr(obj, "last_name", "")
    combined = f"{first} {last}".strip()
    if combined:
        return combined
    return str(obj)


class MedicineBatchSerializer(serializers.ModelSerializer):
    medicine_name = serializers.CharField(source="medicine.name", read_only=True)
    medicine_sku = serializers.CharField(source="medicine.sku", read_only=True)
    is_expired = serializers.SerializerMethodField()

    class Meta:
        model = MedicineBatch
        fields = [
            "id",
            "hospital",
            "medicine",
            "medicine_name",
            "medicine_sku",
            "batch_number",
            "quantity_received",
            "quantity_remaining",
            "expiry_date",
            "cost_price",
            "supplier_name",
            "is_expired",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "hospital", "created_at", "updated_at"]

    def get_is_expired(self, obj: MedicineBatch) -> bool:
        return obj.expiry_date < timezone.localdate()

    def validate(self, attrs):
        qty_received = attrs.get(
            "quantity_received",
            self.instance.quantity_received if self.instance else None,
        )
        qty_remaining = attrs.get(
            "quantity_remaining",
            self.instance.quantity_remaining if self.instance else None,
        )
        if qty_received is not None and qty_remaining is not None and qty_remaining > qty_received:
            raise serializers.ValidationError(
                {"quantity_remaining": "Remaining quantity cannot exceed received quantity."}
            )
        return attrs


class MedicineSerializer(serializers.ModelSerializer):
    is_low_stock = serializers.SerializerMethodField()
    nearest_expiry_date = serializers.SerializerMethodField()

    class Meta:
        model = Medicine
        fields = [
            "id",
            "hospital",
            "sku",
            "name",
            "generic_name",
            "category",
            "dosage_form",
            "strength",
            "unit_price",
            "reorder_level",
            "current_stock",
            "is_low_stock",
            "nearest_expiry_date",
            "manufacturer",
            "requires_prescription",
            "interaction_warnings",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "hospital", "created_at", "updated_at"]

    def get_is_low_stock(self, obj: Medicine) -> bool:
        return obj.current_stock <= obj.reorder_level

    def validate_unit_price(self, value):
        if value < 0:
            raise serializers.ValidationError("Unit price cannot be negative.")
        return value

    def get_nearest_expiry_date(self, obj: Medicine):
        today = timezone.localdate()
        batch = (
            obj.batches.filter(is_active=True, quantity_remaining__gt=0, expiry_date__gte=today)
            .order_by("expiry_date")
            .first()
        )
        return batch.expiry_date if batch else None


class PrescriptionItemSerializer(serializers.ModelSerializer):
    medicine_name = serializers.CharField(source="medicine.name", read_only=True)
    medicine_sku = serializers.CharField(source="medicine.sku", read_only=True)
    unit_price = serializers.DecimalField(
        source="medicine.unit_price", max_digits=12, decimal_places=2, read_only=True
    )
    remaining_to_dispense = serializers.SerializerMethodField()

    class Meta:
        model = PrescriptionItem
        fields = [
            "id",
            "hospital",
            "prescription",
            "medicine",
            "medicine_name",
            "medicine_sku",
            "unit_price",
            "dosage",
            "frequency",
            "duration_days",
            "quantity_prescribed",
            "quantity_dispensed",
            "remaining_to_dispense",
            "instructions",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "hospital", "quantity_dispensed", "created_at", "updated_at"]

    def get_remaining_to_dispense(self, obj: PrescriptionItem) -> int:
        return max(0, obj.quantity_prescribed - obj.quantity_dispensed)


class NestedPrescriptionItemCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = PrescriptionItem
        fields = [
            "medicine",
            "dosage",
            "frequency",
            "duration_days",
            "quantity_prescribed",
            "instructions",
        ]


class PrescriptionSerializer(serializers.ModelSerializer):
    items = PrescriptionItemSerializer(many=True, read_only=True)
    items_input = NestedPrescriptionItemCreateSerializer(
        many=True, write_only=True, required=False, source="items"
    )
    patient_name = serializers.SerializerMethodField()
    doctor_name = serializers.SerializerMethodField()

    class Meta:
        model = Prescription
        fields = [
            "id",
            "hospital",
            "prescription_number",
            "patient",
            "patient_name",
            "doctor",
            "doctor_name",
            "opd_visit",
            "ipd_admission",
            "status",
            "notes",
            "prescribed_at",
            "items",
            "items_input",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "hospital",
            "prescription_number",
            "status",
            "created_at",
            "updated_at",
        ]

    def get_patient_name(self, obj: Prescription) -> str:
        return _display_name(obj.patient)

    def get_doctor_name(self, obj: Prescription) -> str:
        return _display_name(getattr(obj.doctor, "user", None) or obj.doctor)

    def create(self, validated_data):
        items_data = validated_data.pop("items", [])
        prescription = Prescription.objects.create(**validated_data)
        for item_data in items_data:
            PrescriptionItem.objects.create(
                hospital=prescription.hospital,
                prescription=prescription,
                **item_data,
            )
        return prescription


class PharmacyDispenseSerializer(serializers.ModelSerializer):
    prescription_number = serializers.CharField(
        source="prescription.prescription_number", read_only=True
    )
    dispensed_by_name = serializers.SerializerMethodField()

    class Meta:
        model = PharmacyDispense
        fields = [
            "id",
            "hospital",
            "prescription",
            "prescription_number",
            "dispensed_by",
            "dispensed_by_name",
            "dispensed_at",
            "total_amount",
            "counseling_notes",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "hospital",
            "dispensed_by",
            "dispensed_at",
            "created_at",
            "updated_at",
        ]

    def get_dispensed_by_name(self, obj: PharmacyDispense) -> str:
        return _display_name(obj.dispensed_by)


class DispenseItemInputSerializer(serializers.Serializer):
    prescription_item_id = serializers.UUIDField()
    quantity = serializers.IntegerField(min_value=1)


class DispenseActionSerializer(serializers.Serializer):
    items = DispenseItemInputSerializer(many=True, required=False)
    counseling_notes = serializers.CharField(required=False, allow_blank=True, default="")
