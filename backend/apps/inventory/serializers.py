"""Serializers for Inventory, Suppliers, Purchase Orders, and Stock Transactions."""
from __future__ import annotations

from decimal import Decimal

from rest_framework import serializers

from apps.inventory.models import (
    InventoryItem,
    PurchaseOrder,
    PurchaseOrderItem,
    StockTransaction,
    Supplier,
)


class SupplierSerializer(serializers.ModelSerializer):
    class Meta:
        model = Supplier
        fields = [
            "id",
            "hospital",
            "code",
            "name",
            "contact_person",
            "email",
            "phone",
            "address",
            "tax_id",
            "rating",
            "payment_terms",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "hospital", "created_at", "updated_at"]


class InventoryItemSerializer(serializers.ModelSerializer):
    is_low_stock = serializers.BooleanField(read_only=True)

    class Meta:
        model = InventoryItem
        fields = [
            "id",
            "hospital",
            "sku",
            "name",
            "category",
            "unit",
            "current_stock",
            "reorder_level",
            "unit_cost",
            "location",
            "is_low_stock",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "hospital", "created_at", "updated_at"]

    def validate_current_stock(self, value: Decimal) -> Decimal:
        if value < 0:
            raise serializers.ValidationError("Current stock cannot be negative.")
        return value

    def validate_reorder_level(self, value: Decimal) -> Decimal:
        if value < 0:
            raise serializers.ValidationError("Reorder level cannot be negative.")
        return value

    def validate_unit_cost(self, value: Decimal) -> Decimal:
        if value < 0:
            raise serializers.ValidationError("Unit cost cannot be negative.")
        return value


class PurchaseOrderItemSerializer(serializers.ModelSerializer):
    item_sku = serializers.CharField(source="item.sku", read_only=True)
    item_name = serializers.CharField(source="item.name", read_only=True)
    line_total = serializers.SerializerMethodField()

    class Meta:
        model = PurchaseOrderItem
        fields = [
            "id",
            "hospital",
            "purchase_order",
            "item",
            "item_sku",
            "item_name",
            "quantity_ordered",
            "quantity_received",
            "unit_cost",
            "line_total",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "hospital", "quantity_received", "created_at", "updated_at"]

    def get_line_total(self, obj: PurchaseOrderItem) -> str:
        return str((Decimal(obj.quantity_ordered) * Decimal(obj.unit_cost)).quantize(Decimal("0.01")))

    def validate_quantity_ordered(self, value: Decimal) -> Decimal:
        if value <= 0:
            raise serializers.ValidationError("Ordered quantity must be greater than zero.")
        return value

    def validate_unit_cost(self, value: Decimal) -> Decimal:
        if value < 0:
            raise serializers.ValidationError("Unit cost cannot be negative.")
        return value


class PurchaseOrderNestedItemInputSerializer(serializers.Serializer):
    item = serializers.PrimaryKeyRelatedField(queryset=InventoryItem.objects.all())
    quantity_ordered = serializers.DecimalField(max_digits=12, decimal_places=2)
    unit_cost = serializers.DecimalField(max_digits=12, decimal_places=2)

    def validate_quantity_ordered(self, value: Decimal) -> Decimal:
        if value <= 0:
            raise serializers.ValidationError("Ordered quantity must be greater than zero.")
        return value


class PurchaseOrderSerializer(serializers.ModelSerializer):
    supplier_name = serializers.CharField(source="supplier.name", read_only=True)
    created_by_name = serializers.SerializerMethodField()
    approved_by_name = serializers.SerializerMethodField()
    items = serializers.SerializerMethodField()
    order_items = PurchaseOrderNestedItemInputSerializer(many=True, write_only=True, required=False)

    class Meta:
        model = PurchaseOrder
        fields = [
            "id",
            "hospital",
            "po_number",
            "supplier",
            "supplier_name",
            "created_by",
            "created_by_name",
            "approved_by",
            "approved_by_name",
            "status",
            "expected_delivery_date",
            "total_amount",
            "items",
            "order_items",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "hospital",
            "po_number",
            "created_by",
            "approved_by",
            "total_amount",
            "created_at",
            "updated_at",
        ]

    def get_items(self, obj: PurchaseOrder):
        return PurchaseOrderItemSerializer(obj.items.filter(is_active=True), many=True).data

    def get_created_by_name(self, obj: PurchaseOrder) -> str:
        if not obj.created_by_id:
            return ""
        return obj.created_by.get_full_name() or obj.created_by.email

    def get_approved_by_name(self, obj: PurchaseOrder) -> str:
        if not obj.approved_by_id:
            return ""
        return obj.approved_by.get_full_name() or obj.approved_by.email

    def create(self, validated_data):
        order_items = validated_data.pop("order_items", [])
        po = super().create(validated_data)
        for line in order_items:
            PurchaseOrderItem.objects.create(
                hospital=po.hospital,
                purchase_order=po,
                **line,
            )
        return po


class ReceiveGoodsItemInputSerializer(serializers.Serializer):
    po_item_id = serializers.UUIDField(required=False)
    item_id = serializers.UUIDField(required=False)
    quantity_received = serializers.DecimalField(max_digits=12, decimal_places=2)

    def validate_quantity_received(self, value: Decimal) -> Decimal:
        if value <= 0:
            raise serializers.ValidationError("Received quantity must be greater than zero.")
        return value

    def validate(self, attrs):
        if not attrs.get("po_item_id") and not attrs.get("item_id"):
            raise serializers.ValidationError("Provide either po_item_id or item_id.")
        return attrs


class ReceiveGoodsInputSerializer(serializers.Serializer):
    items = ReceiveGoodsItemInputSerializer(many=True, required=False)
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class StockTransactionSerializer(serializers.ModelSerializer):
    item_sku = serializers.CharField(source="item.sku", read_only=True)
    item_name = serializers.CharField(source="item.name", read_only=True)
    performed_by_name = serializers.SerializerMethodField()

    class Meta:
        model = StockTransaction
        fields = [
            "id",
            "hospital",
            "item",
            "item_sku",
            "item_name",
            "transaction_type",
            "quantity",
            "reference_number",
            "performed_by",
            "performed_by_name",
            "notes",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "hospital", "performed_by", "created_at", "updated_at"]

    def get_performed_by_name(self, obj: StockTransaction) -> str:
        if not obj.performed_by_id:
            return ""
        return obj.performed_by.get_full_name() or obj.performed_by.email

    def validate(self, attrs):
        tx_type = attrs.get("transaction_type")
        qty = attrs.get("quantity")
        if tx_type in {"IN", "OUT"} and qty is not None and qty <= 0:
            raise serializers.ValidationError({"quantity": "Quantity must be greater than zero for IN/OUT."})
        return attrs
