"""Atomic bed-to-bed patient transfer service for MediCore Wards & IPD."""
from __future__ import annotations

from common.exceptions import BusinessRuleViolation
from django.db import transaction
from django.utils import timezone

from apps.ipd.models import IPDAdmission
from apps.wards.models import Bed, BedAllocation


@transaction.atomic
def transfer_patient_bed(
    source_bed_id: str,
    target_bed_id: str,
    actor,
    transfer_reason: str = "",
) -> dict[str, str]:
    """Atomically move an occupied bed's active patient/admission to an available target bed."""
    if str(source_bed_id) == str(target_bed_id):
        raise BusinessRuleViolation("Source bed and target bed must be different.")

    source_bed = Bed.objects.select_for_update().get(pk=source_bed_id, is_active=True)
    target_bed = Bed.objects.select_for_update().get(pk=target_bed_id, is_active=True)

    if source_bed.hospital_id != target_bed.hospital_id:
        raise BusinessRuleViolation("Cannot transfer patient across different hospitals.")
    if source_bed.status != "OCCUPIED":
        raise BusinessRuleViolation(f"Source bed {source_bed.bed_number} is not OCCUPIED.")
    if target_bed.status != "AVAILABLE":
        raise BusinessRuleViolation(f"Target bed {target_bed.bed_number} is not AVAILABLE.")

    current_alloc = (
        BedAllocation.objects.select_for_update()
        .filter(bed=source_bed, is_current=True, is_active=True)
        .first()
    )
    if current_alloc is None:
        raise BusinessRuleViolation("No active bed allocation found on source bed.")

    now = timezone.now()
    current_alloc.is_current = False
    current_alloc.released_at = now
    current_alloc.transfer_reason = transfer_reason or f"Transferred to {target_bed.bed_number}"
    current_alloc.save(update_fields=["is_current", "released_at", "transfer_reason", "updated_at"])

    source_bed.status = "CLEANING"
    source_bed.save(update_fields=["status", "updated_at"])

    new_alloc = BedAllocation.objects.create(
        hospital=target_bed.hospital,
        bed=target_bed,
        patient=current_alloc.patient,
        admission=current_alloc.admission,
        allocated_by=actor,
        allocated_at=now,
        is_current=True,
    )
    target_bed.status = "OCCUPIED"
    target_bed.save(update_fields=["status", "updated_at"])

    if current_alloc.admission_id:
        IPDAdmission.objects.filter(pk=current_alloc.admission_id).update(
            ward=target_bed.ward,
            bed=target_bed,
        )

    return {
        "source_bed": source_bed.bed_number,
        "target_bed": target_bed.bed_number,
        "allocation_id": str(new_alloc.id),
        "patient_id": str(current_alloc.patient_id),
    }
