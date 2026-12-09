"""ViewSets for Suppliers, Inventory Items, Purchase Orders, and Stock Transactions."""
from __future__ import annotations

from decimal import Decimal

from common.exceptions import BusinessRuleViolation
from common.mixins import HospitalTenantQuerysetMixin
from common.permissions import CLINICAL_ROLES, INVENTORY_ROLES
from django.db import transaction
from django.db.models import F
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.inventory.models import (
    InventoryItem,
    PurchaseOrder,
    PurchaseOrderItem,
    StockTransaction,
    Supplier,
)
from apps.inventory.serializers import (
    InventoryItemSerializer,
    PurchaseOrderItemSerializer,
    PurchaseOrderSerializer,
    ReceiveGoodsInputSerializer,
    StockTransactionSerializer,
    SupplierSerializer,
)


class SupplierViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """CRUD for inventory suppliers and vendors."""

    queryset = Supplier.objects.select_related("hospital").all()
    serializer_class = SupplierSerializer
    allowed_roles = INVENTORY_ROLES
    read_roles = INVENTORY_ROLES
    search_fields = ["code", "name", "contact_person", "email", "tax_id"]
    filterset_fields = ["hospital", "payment_terms"]
    ordering_fields = ["name", "code", "rating", "created_at"]


class InventoryItemViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """CRUD and low-stock monitoring for inventory items."""

    queryset = InventoryItem.objects.select_related("hospital").all()
    serializer_class = InventoryItemSerializer
    allowed_roles = INVENTORY_ROLES
    read_roles = INVENTORY_ROLES | CLINICAL_ROLES
    search_fields = ["sku", "name", "location"]
    filterset_fields = ["category", "hospital"]
    ordering_fields = ["name", "sku", "current_stock", "reorder_level", "created_at"]

    @action(detail=False, methods=["get"], url_path="low_stock")
    def low_stock(self, request):
        qs = self.get_queryset().filter(current_stock__lte=F("reorder_level"))
        page = self.paginate_queryset(qs)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(qs, many=True)
        return Response(serializer.data)


class PurchaseOrderViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """CRUD and approval/goods-receipt workflow for purchase orders."""

    queryset = (
        PurchaseOrder.objects.select_related("hospital", "supplier", "created_by", "approved_by")
        .prefetch_related("items", "items__item")
        .all()
    )
    serializer_class = PurchaseOrderSerializer
    allowed_roles = INVENTORY_ROLES
    read_roles = INVENTORY_ROLES
    search_fields = ["po_number", "supplier__name", "supplier__code"]
    filterset_fields = ["status", "supplier", "hospital"]
    ordering_fields = ["created_at", "expected_delivery_date", "total_amount", "status"]

    def perform_create(self, serializer):
        model = serializer.Meta.model
        has_hospital = any(f.name == "hospital" for f in model._meta.fields)
        kwargs = {"created_by": self.request.user}
        if has_hospital and "hospital" not in serializer.validated_data:
            hospital_id = self.get_hospital_id()
            if hospital_id:
                kwargs["hospital_id"] = hospital_id
        serializer.save(**kwargs)

    @action(detail=True, methods=["post"])
    def submit(self, request, pk=None):
        po = self.get_object()
        if po.status != "DRAFT":
            raise BusinessRuleViolation(f"Only DRAFT purchase orders can be submitted (current: {po.status}).")
        if not po.items.filter(is_active=True).exists():
            raise BusinessRuleViolation("Cannot submit a purchase order without line items.")
        po.status = "SUBMITTED"
        po.save(update_fields=["status", "updated_at"])
        return Response(PurchaseOrderSerializer(po).data)

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        po = self.get_object()
        if po.status not in {"DRAFT", "SUBMITTED"}:
            raise BusinessRuleViolation(f"Cannot approve purchase order in status {po.status}.")
        po.status = "APPROVED"
        po.approved_by = request.user
        po.save(update_fields=["status", "approved_by", "updated_at"])
        return Response(PurchaseOrderSerializer(po).data)

    @action(detail=True, methods=["post"], url_path="receive_goods")
    @transaction.atomic
    def receive_goods(self, request, pk=None):
        input_serializer = ReceiveGoodsInputSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)

        po = PurchaseOrder.objects.select_for_update().get(pk=self.get_object().pk)
        if po.status != "APPROVED":
            raise BusinessRuleViolation(f"Goods can only be received for APPROVED purchase orders (current: {po.status}).")

        active_items = list(po.items.select_for_update().filter(is_active=True))
        if not active_items:
            raise BusinessRuleViolation("Purchase order has no active line items to receive.")

        requested_items = input_serializer.validated_data.get("items") or []
        notes = input_serializer.validated_data.get("notes", "")

        receipt_plan: list[tuple[PurchaseOrderItem, Decimal]] = []
        if not requested_items:
            for po_item in active_items:
                remaining = po_item.quantity_ordered - po_item.quantity_received
                if remaining > Decimal("0.00"):
                    receipt_plan.append((po_item, remaining))
        else:
            by_po_item_id = {str(x.id): x for x in active_items}
            by_item_id = {str(x.item_id): x for x in active_items}
            for entry in requested_items:
                po_item = None
                if entry.get("po_item_id"):
                    po_item = by_po_item_id.get(str(entry["po_item_id"]))
                elif entry.get("item_id"):
                    po_item = by_item_id.get(str(entry["item_id"]))
                if po_item is None:
                    raise BusinessRuleViolation("Referenced line item does not belong to this purchase order.")
                qty = entry["quantity_received"]
                remaining = po_item.quantity_ordered - po_item.quantity_received
                if qty > remaining:
                    raise BusinessRuleViolation(
                        f"Received quantity ({qty}) exceeds remaining ordered quantity ({remaining}) for {po_item.item.sku}."
                    )
                receipt_plan.append((po_item, qty))

        if not receipt_plan:
            raise BusinessRuleViolation("No remaining quantities to receive on this purchase order.")

        for po_item, qty in receipt_plan:
            inv_item = InventoryItem.objects.select_for_update().get(pk=po_item.item_id)
            inv_item.current_stock = (Decimal(inv_item.current_stock) + qty).quantize(Decimal("0.01"))
            inv_item.save(update_fields=["current_stock", "updated_at"])

            po_item.quantity_received = (Decimal(po_item.quantity_received) + qty).quantize(Decimal("0.01"))
            po_item.save(update_fields=["quantity_received", "updated_at"])

            StockTransaction.objects.create(
                hospital=po.hospital,
                item=inv_item,
                transaction_type="IN",
                quantity=qty,
                reference_number=po.po_number,
                performed_by=request.user,
                notes=notes or f"Goods received against PO {po.po_number}",
            )

        all_received = all(
            line.quantity_received >= line.quantity_ordered
            for line in po.items.filter(is_active=True)
        )
        if all_received:
            po.status = "RECEIVED"
            po.save(update_fields=["status", "updated_at"])

        return Response(PurchaseOrderSerializer(po).data)


class PurchaseOrderItemViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """CRUD for purchase order line items."""

    queryset = PurchaseOrderItem.objects.select_related("hospital", "purchase_order", "item").all()
    serializer_class = PurchaseOrderItemSerializer
    allowed_roles = INVENTORY_ROLES
    read_roles = INVENTORY_ROLES
    search_fields = ["purchase_order__po_number", "item__sku", "item__name"]
    filterset_fields = ["purchase_order", "item", "hospital"]

    def perform_create(self, serializer):
        po = serializer.validated_data["purchase_order"]
        if po.status in {"RECEIVED", "CANCELLED"}:
            raise BusinessRuleViolation(f"Cannot modify items on a {po.status} purchase order.")
        serializer.save(hospital_id=po.hospital_id)

    def perform_destroy(self, instance):
        po = instance.purchase_order
        super().perform_destroy(instance)
        po.recalculate_total(save=True)


class StockTransactionViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """Stock movement ledger applying IN/OUT/ADJUSTMENT mutations atomically."""

    queryset = StockTransaction.objects.select_related("hospital", "item", "performed_by").all()
    serializer_class = StockTransactionSerializer
    allowed_roles = INVENTORY_ROLES
    read_roles = INVENTORY_ROLES
    search_fields = ["reference_number", "notes", "item__sku", "item__name"]
    filterset_fields = ["transaction_type", "item", "hospital"]
    ordering_fields = ["created_at", "quantity"]

    @transaction.atomic
    def perform_create(self, serializer):
        item = InventoryItem.objects.select_for_update().get(pk=serializer.validated_data["item"].pk)
        hospital_id = self.get_hospital_id()
        if hospital_id and str(item.hospital_id) != str(hospital_id):
            raise BusinessRuleViolation("Inventory item does not belong to the active hospital.")

        tx_type = serializer.validated_data["transaction_type"]
        qty = serializer.validated_data["quantity"]

        if tx_type == "IN":
            new_stock = Decimal(item.current_stock) + qty
        elif tx_type == "OUT":
            if Decimal(item.current_stock) < qty:
                raise BusinessRuleViolation(
                    f"Insufficient stock for {item.sku}: available {item.current_stock}, requested {qty}."
                )
            new_stock = Decimal(item.current_stock) - qty
        else:  # ADJUSTMENT
            new_stock = Decimal(item.current_stock) + qty
            if new_stock < Decimal("0.00"):
                raise BusinessRuleViolation("Stock adjustment cannot result in negative inventory.")

        item.current_stock = new_stock.quantize(Decimal("0.01"))
        item.save(update_fields=["current_stock", "updated_at"])

        serializer.save(
            hospital_id=item.hospital_id,
            performed_by=self.request.user,
        )
