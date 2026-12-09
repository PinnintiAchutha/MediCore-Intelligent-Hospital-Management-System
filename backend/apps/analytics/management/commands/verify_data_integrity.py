"""Management command to audit relational & financial data integrity across MediCore."""
from __future__ import annotations

import json
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db.models import Count, DecimalField, ExpressionWrapper, F, Q
from django.utils import timezone

from apps.billing.models import Invoice
from apps.inventory.models import InventoryItem
from apps.pharmacy.models import MedicineBatch
from apps.wards.models import Bed, BedAllocation


def collect_integrity_report() -> dict[str, object]:
    """Runs cross-module invariant checks and returns structured anomalies report."""
    today = timezone.localdate()

    # 1. Beds marked OCCUPIED without an active released_at__isnull BedAllocation
    active_alloc_bed_ids = set(
        BedAllocation.objects.filter(released_at__isnull=True, is_active=True).values_list("bed_id", flat=True)
    )
    occupied_beds = set(Bed.objects.filter(status="OCCUPIED", is_active=True).values_list("id", flat=True))
    orphan_occupied_beds = len(occupied_beds - active_alloc_bed_ids)

    # 2. Duplicate active allocations for the same bed
    dup_allocations = (
        BedAllocation.objects.filter(released_at__isnull=True, is_active=True)
        .values("bed_id")
        .annotate(cnt=Count("id"))
        .filter(cnt__gt=1)
        .count()
    )

    # 3. Negative pharmacy batch quantities or expired stock still marked > 0
    negative_batches = MedicineBatch.objects.filter(quantity_remaining__lt=0).count()
    expired_stock_batches = MedicineBatch.objects.filter(
        expiry_date__lt=today, quantity_remaining__gt=0, is_active=True
    ).count()

    # 4. Negative inventory quantities
    negative_inventory = InventoryItem.objects.filter(current_stock__lt=0).count()

    # 5. Invoice balance anomalies using DB-level expression total_amount - paid_amount
    inv_with_balance = Invoice.objects.filter(is_active=True).annotate(
        computed_balance=ExpressionWrapper(
            F("total_amount") - F("paid_amount"),
            output_field=DecimalField(max_digits=12, decimal_places=2),
        )
    )
    bad_paid_invoices = inv_with_balance.filter(status="PAID").filter(~Q(computed_balance=Decimal("0.00"))).count()
    negative_balance_invoices = inv_with_balance.filter(computed_balance__lt=Decimal("0.00")).count()

    total_anomalies = (
        orphan_occupied_beds
        + dup_allocations
        + negative_batches
        + negative_inventory
        + bad_paid_invoices
        + negative_balance_invoices
    )

    return {
        "checked_at": timezone.now().isoformat(),
        "status": "HEALTHY" if total_anomalies == 0 else "ISSUES_DETECTED",
        "total_critical_anomalies": total_anomalies,
        "expired_stock_batches_warning": expired_stock_batches,
        "checks": {
            "orphan_occupied_beds": orphan_occupied_beds,
            "duplicate_active_bed_allocations": dup_allocations,
            "negative_medicine_batches": negative_batches,
            "negative_inventory_items": negative_inventory,
            "paid_invoices_nonzero_balance": bad_paid_invoices,
            "negative_balance_invoices": negative_balance_invoices,
        },
    }


class Command(BaseCommand):
    """CLI entrypoint for inspecting database invariants across MediCore apps."""

    help = "Verify cross-module clinical, pharmacy, bed, and billing data invariants."

    def add_arguments(self, parser) -> None:
        parser.add_argument("--json", action="store_true", help="Print structured JSON output.")

    def handle(self, *args, **options) -> None:
        report = collect_integrity_report()
        if options["json"]:
            self.stdout.write(json.dumps(report, indent=2))
        else:
            self.stdout.write(
                f"Integrity Status: {report['status']} | Critical anomalies: {report['total_critical_anomalies']} | "
                f"Expired batch warnings: {report['expired_stock_batches_warning']}"
            )
