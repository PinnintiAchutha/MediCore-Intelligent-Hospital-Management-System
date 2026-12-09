"""ViewSets for Billing Invoices, Line Items, and Payments."""
from __future__ import annotations

from decimal import Decimal

from common.exceptions import BusinessRuleViolation
from common.mixins import HospitalTenantQuerysetMixin
from common.permissions import FINANCE_ROLES, ROLE_PATIENT, ROLE_SUPER_ADMIN
from django.db import transaction
from django.db.models import Count, F, Sum
from django.http import HttpResponse
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.billing.dunning_service import compute_receivables_aging
from apps.billing.models import Invoice, InvoiceLineItem, Payment
from apps.billing.serializers import (
    InvoiceLineItemSerializer,
    InvoiceSerializer,
    PaymentSerializer,
    RecordPaymentInputSerializer,
)
from apps.billing.services import generate_invoice_pdf_bytes


def _sync_invoice_payment_status(invoice: Invoice) -> None:
    """Recompute paid_amount from completed payments and update invoice status."""
    completed_total = (
        invoice.payments.filter(is_active=True, status="COMPLETED").aggregate(total=Sum("amount"))["total"]
        or Decimal("0.00")
    )
    invoice.paid_amount = Decimal(completed_total).quantize(Decimal("0.01"))
    if invoice.status not in {"CANCELLED", "REFUNDED"}:
        if invoice.total_amount > 0 and invoice.paid_amount >= invoice.total_amount:
            invoice.status = "PAID"
        elif invoice.paid_amount > 0:
            invoice.status = "PARTIALLY_PAID"
        elif invoice.status in {"PAID", "PARTIALLY_PAID"}:
            invoice.status = "ISSUED"
    invoice.save(update_fields=["paid_amount", "status", "updated_at"])


class InvoiceViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """CRUD and billing workflow actions for patient invoices."""

    queryset = Invoice.objects.select_related("hospital", "patient").prefetch_related("line_items").all()
    serializer_class = InvoiceSerializer
    allowed_roles = FINANCE_ROLES
    read_roles = FINANCE_ROLES | {ROLE_PATIENT}
    search_fields = ["invoice_number", "encounter_ref", "notes"]
    filterset_fields = ["status", "encounter_type", "patient", "due_date", "hospital"]
    ordering_fields = ["created_at", "due_date", "total_amount", "paid_amount", "status"]

    @action(detail=True, methods=["post"])
    def issue(self, request, pk=None):
        invoice = self.get_object()
        if invoice.status != "DRAFT":
            raise BusinessRuleViolation(f"Only DRAFT invoices can be issued (current status: {invoice.status}).")
        invoice.recalculate_totals(save=False)
        invoice.status = "ISSUED"
        invoice.save(update_fields=["subtotal", "total_amount", "status", "updated_at"])
        return Response(InvoiceSerializer(invoice).data)

    @action(detail=True, methods=["post"], url_path="record_payment")
    @transaction.atomic
    def record_payment(self, request, pk=None):
        serializer = RecordPaymentInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        invoice = Invoice.objects.select_for_update().get(pk=self.get_object().pk)
        if invoice.status in {"CANCELLED", "REFUNDED"}:
            raise BusinessRuleViolation(f"Cannot record payment for a {invoice.status} invoice.")
        if invoice.status == "PAID" or invoice.balance_due <= Decimal("0.00"):
            raise BusinessRuleViolation("Invoice is already fully paid.")

        amount = serializer.validated_data["amount"]
        if amount > invoice.balance_due:
            raise BusinessRuleViolation(
                f"Payment amount ({amount}) exceeds remaining balance due ({invoice.balance_due})."
            )

        payment = Payment.objects.create(
            hospital=invoice.hospital,
            invoice=invoice,
            patient=invoice.patient,
            amount=amount,
            payment_method=serializer.validated_data["payment_method"],
            transaction_ref=serializer.validated_data.get("transaction_ref", ""),
            received_by=request.user,
            paid_at=serializer.validated_data["paid_at"],
            status="COMPLETED",
        )

        invoice.paid_amount = (Decimal(invoice.paid_amount) + amount).quantize(Decimal("0.01"))
        if invoice.paid_amount >= invoice.total_amount:
            invoice.status = "PAID"
        else:
            invoice.status = "PARTIALLY_PAID"
        invoice.save(update_fields=["paid_amount", "status", "updated_at"])

        return Response(
            {
                "invoice": InvoiceSerializer(invoice).data,
                "payment": PaymentSerializer(payment).data,
            },
            status=status.HTTP_201_CREATED,
        )

    @action(detail=False, methods=["get"])
    def summary(self, request):
        qs = self.get_queryset()
        active_billable = qs.exclude(status__in=["CANCELLED", "REFUNDED"])
        totals = active_billable.aggregate(
            total_billed=Sum("total_amount"),
            total_collected=Sum("paid_amount"),
        )
        total_billed = totals["total_billed"] or Decimal("0.00")
        total_collected = totals["total_collected"] or Decimal("0.00")

        receivables_qs = active_billable.filter(status__in=["ISSUED", "PARTIALLY_PAID", "OVERDUE"])
        receivables_agg = receivables_qs.aggregate(
            total_receivables=Sum(F("total_amount") - F("paid_amount")),
        )
        total_receivables = receivables_agg["total_receivables"] or Decimal("0.00")

        overdue_qs = active_billable.filter(status="OVERDUE")
        overdue_agg = overdue_qs.aggregate(
            overdue_amount=Sum(F("total_amount") - F("paid_amount")),
        )

        status_rows = qs.values("status").annotate(
            count=Count("id"),
            total_amount=Sum("total_amount"),
            paid_amount=Sum("paid_amount"),
        )
        by_status = {
            row["status"]: {
                "count": row["count"],
                "total_amount": str(row["total_amount"] or Decimal("0.00")),
                "paid_amount": str(row["paid_amount"] or Decimal("0.00")),
            }
            for row in status_rows
        }

        return Response(
            {
                "total_invoices": qs.count(),
                "total_billed": str(total_billed),
                "total_revenue": str(total_collected),
                "total_receivables": str(total_receivables),
                "overdue_count": overdue_qs.count(),
                "overdue_amount": str(overdue_agg["overdue_amount"] or Decimal("0.00")),
                "by_status": by_status,
            }
        )

    @action(detail=True, methods=["get"])
    def download_receipt(self, request, pk=None):
        """Generate and return a ReportLab PDF receipt for this invoice."""
        invoice = self.get_object()
        pdf_bytes = generate_invoice_pdf_bytes(invoice)
        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        response["Content-Disposition"] = f'inline; filename="{invoice.invoice_number}.pdf"'
        return response

    @action(detail=False, methods=["get"], url_path="aging-report")
    def aging_report(self, request):
        """Return accounts receivable aging buckets and overdue dunning queue."""
        if getattr(request.user, "role", None) not in (FINANCE_ROLES | {ROLE_SUPER_ADMIN}):
            return Response({"error": True, "detail": "Forbidden"}, status=status.HTTP_403_FORBIDDEN)
        hospital_id = self.get_hospital_id()
        return Response(compute_receivables_aging(hospital_id=hospital_id))


class InvoiceLineItemViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """CRUD for invoice line items with automatic invoice total recalculation."""

    queryset = InvoiceLineItem.objects.select_related("hospital", "invoice", "invoice__patient").all()
    serializer_class = InvoiceLineItemSerializer
    allowed_roles = FINANCE_ROLES
    read_roles = FINANCE_ROLES | {ROLE_PATIENT}
    search_fields = ["service_type", "description", "invoice__invoice_number"]
    filterset_fields = ["invoice", "service_type", "hospital"]
    ordering_fields = ["created_at", "line_total"]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if getattr(user, "role", None) == ROLE_PATIENT:
            return qs.filter(invoice__patient__user=user)
        return qs

    def perform_create(self, serializer):
        invoice = serializer.validated_data["invoice"]
        hospital_id = self.get_hospital_id()
        if hospital_id and str(invoice.hospital_id) != str(hospital_id):
            raise BusinessRuleViolation("Invoice does not belong to the active hospital.")
        serializer.save(hospital_id=invoice.hospital_id)

    def perform_destroy(self, instance):
        invoice = instance.invoice
        super().perform_destroy(instance)
        invoice.recalculate_totals(save=True)


class PaymentViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """CRUD for payments recorded against invoices."""

    queryset = Payment.objects.select_related("hospital", "invoice", "patient", "received_by").all()
    serializer_class = PaymentSerializer
    allowed_roles = FINANCE_ROLES
    read_roles = FINANCE_ROLES | {ROLE_PATIENT}
    search_fields = ["payment_number", "transaction_ref", "invoice__invoice_number"]
    filterset_fields = ["status", "payment_method", "invoice", "patient", "hospital"]
    ordering_fields = ["paid_at", "amount", "created_at"]

    @transaction.atomic
    def perform_create(self, serializer):
        invoice = Invoice.objects.select_for_update().get(pk=serializer.validated_data["invoice"].pk)
        if invoice.status in {"CANCELLED", "REFUNDED"}:
            raise BusinessRuleViolation(f"Cannot add payment to a {invoice.status} invoice.")
        patient = serializer.validated_data.get("patient") or invoice.patient
        if patient.pk != invoice.patient_id:
            raise BusinessRuleViolation("Payment patient must match the invoice patient.")
        payment = serializer.save(
            hospital_id=invoice.hospital_id,
            patient=patient,
            received_by=self.request.user,
        )
        if payment.status == "COMPLETED":
            _sync_invoice_payment_status(invoice)

    @transaction.atomic
    def perform_update(self, serializer):
        payment = serializer.save()
        invoice = Invoice.objects.select_for_update().get(pk=payment.invoice_id)
        _sync_invoice_payment_status(invoice)
