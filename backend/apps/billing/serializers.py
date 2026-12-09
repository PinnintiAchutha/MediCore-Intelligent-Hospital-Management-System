"""Serializers for Billing Invoices, Line Items, and Payments."""
from __future__ import annotations

from decimal import Decimal

from django.utils import timezone
from rest_framework import serializers

from apps.billing.models import Invoice, InvoiceLineItem, Payment


class InvoiceLineItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = InvoiceLineItem
        fields = [
            "id",
            "hospital",
            "invoice",
            "service_type",
            "description",
            "quantity",
            "unit_price",
            "line_total",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "hospital", "line_total", "created_at", "updated_at"]

    def validate_quantity(self, value: Decimal) -> Decimal:
        if value <= 0:
            raise serializers.ValidationError("Quantity must be greater than zero.")
        return value

    def validate_unit_price(self, value: Decimal) -> Decimal:
        if value < 0:
            raise serializers.ValidationError("Unit price cannot be negative.")
        return value


class InvoiceLineItemNestedInputSerializer(serializers.Serializer):
    service_type = serializers.CharField(max_length=60)
    description = serializers.CharField(max_length=255)
    quantity = serializers.DecimalField(max_digits=10, decimal_places=2, default=Decimal("1.00"))
    unit_price = serializers.DecimalField(max_digits=12, decimal_places=2)

    def validate_quantity(self, value: Decimal) -> Decimal:
        if value <= 0:
            raise serializers.ValidationError("Quantity must be greater than zero.")
        return value

    def validate_unit_price(self, value: Decimal) -> Decimal:
        if value < 0:
            raise serializers.ValidationError("Unit price cannot be negative.")
        return value


class PaymentSerializer(serializers.ModelSerializer):
    invoice_number = serializers.CharField(source="invoice.invoice_number", read_only=True)
    patient_display = serializers.SerializerMethodField()
    received_by_name = serializers.SerializerMethodField()

    class Meta:
        model = Payment
        fields = [
            "id",
            "hospital",
            "payment_number",
            "invoice",
            "invoice_number",
            "patient",
            "patient_display",
            "amount",
            "payment_method",
            "transaction_ref",
            "received_by",
            "received_by_name",
            "paid_at",
            "status",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "hospital",
            "payment_number",
            "received_by",
            "created_at",
            "updated_at",
        ]

    def get_patient_display(self, obj: Payment) -> str:
        return str(obj.patient) if obj.patient_id else ""

    def get_received_by_name(self, obj: Payment) -> str:
        if not obj.received_by_id:
            return ""
        return obj.received_by.get_full_name() or obj.received_by.email

    def validate_amount(self, value: Decimal) -> Decimal:
        if value <= 0:
            raise serializers.ValidationError("Payment amount must be greater than zero.")
        return value


class InvoiceSerializer(serializers.ModelSerializer):
    line_items = serializers.SerializerMethodField()
    items = InvoiceLineItemNestedInputSerializer(many=True, write_only=True, required=False)
    balance_due = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    patient_display = serializers.SerializerMethodField()

    class Meta:
        model = Invoice
        fields = [
            "id",
            "hospital",
            "invoice_number",
            "patient",
            "patient_display",
            "encounter_type",
            "encounter_ref",
            "subtotal",
            "discount_amount",
            "tax_amount",
            "total_amount",
            "paid_amount",
            "balance_due",
            "status",
            "due_date",
            "notes",
            "line_items",
            "items",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "hospital",
            "invoice_number",
            "subtotal",
            "total_amount",
            "paid_amount",
            "created_at",
            "updated_at",
        ]

    def get_line_items(self, obj: Invoice):
        qs = obj.line_items.filter(is_active=True)
        return InvoiceLineItemSerializer(qs, many=True).data

    def get_patient_display(self, obj: Invoice) -> str:
        return str(obj.patient) if obj.patient_id else ""

    def validate_discount_amount(self, value: Decimal) -> Decimal:
        if value < 0:
            raise serializers.ValidationError("Discount amount cannot be negative.")
        return value

    def validate_tax_amount(self, value: Decimal) -> Decimal:
        if value < 0:
            raise serializers.ValidationError("Tax amount cannot be negative.")
        return value

    def create(self, validated_data):
        items_data = validated_data.pop("items", [])
        invoice = super().create(validated_data)
        for item in items_data:
            InvoiceLineItem.objects.create(
                hospital=invoice.hospital,
                invoice=invoice,
                **item,
            )
        return invoice


class RecordPaymentInputSerializer(serializers.Serializer):
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    payment_method = serializers.ChoiceField(choices=Payment.PAYMENT_METHODS, default="CASH")
    transaction_ref = serializers.CharField(max_length=120, required=False, allow_blank=True, default="")
    paid_at = serializers.DateTimeField(required=False, default=timezone.now)

    def validate_amount(self, value: Decimal) -> Decimal:
        if value <= 0:
            raise serializers.ValidationError("Payment amount must be greater than zero.")
        return value
