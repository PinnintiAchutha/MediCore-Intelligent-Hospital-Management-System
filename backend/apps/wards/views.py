"""ViewSets for Ward Management and Bed Allocation APIs."""
from __future__ import annotations

from common.exceptions import BusinessRuleViolation
from common.mixins import HospitalTenantQuerysetMixin
from common.permissions import ADMIN_ROLES, FRONT_DESK_ROLES, ROLE_PATIENT
from django.apps import apps as django_apps
from django.db import transaction
from django.db.models import Count, Q
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.wards.models import Bed, BedAllocation, Ward
from apps.wards.serializers import (
    BedAllocateSerializer,
    BedAllocationSerializer,
    BedReleaseSerializer,
    BedSerializer,
    WardSerializer,
)
from apps.wards.transfer_service import transfer_patient_bed


class WardViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """Hospital-scoped ward CRUD with live bed availability counts."""

    queryset = (
        Ward.objects.select_related("hospital", "department")
        .annotate(
            _available_beds_count=Count(
                "beds",
                filter=Q(beds__is_active=True, beds__status=Bed.Status.AVAILABLE),
            ),
            _occupied_beds_count=Count(
                "beds",
                filter=Q(beds__is_active=True, beds__status=Bed.Status.OCCUPIED),
            ),
        )
        .all()
    )
    serializer_class = WardSerializer
    allowed_roles = ADMIN_ROLES
    read_roles = FRONT_DESK_ROLES
    search_fields = ["code", "name", "floor", "department__name"]
    filterset_fields = ["department", "ward_type", "gender_policy", "hospital"]
    ordering_fields = ["name", "code", "total_beds", "created_at"]


class BedViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """Bed inventory management with allocate, release, clean, and occupancy actions."""

    queryset = Bed.objects.select_related("hospital", "ward", "ward__department").all()
    serializer_class = BedSerializer
    allowed_roles = FRONT_DESK_ROLES
    read_roles = FRONT_DESK_ROLES
    search_fields = ["bed_number", "ward__code", "ward__name"]
    filterset_fields = ["ward", "bed_type", "status", "hospital"]
    ordering_fields = ["bed_number", "daily_rate", "status", "created_at"]

    def perform_create(self, serializer):
        ward = serializer.validated_data["ward"]
        serializer.save(hospital_id=ward.hospital_id)

    @action(detail=True, methods=["post"])
    def allocate(self, request, pk=None):
        """Allocate an AVAILABLE bed to a patient and mark the bed OCCUPIED."""
        input_serializer = BedAllocateSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        data = input_serializer.validated_data

        Patient = django_apps.get_model("patients", "Patient")
        patient = Patient.objects.filter(id=data["patient"], is_active=True).first()
        if not patient:
            raise BusinessRuleViolation("Active patient not found.")

        admission_id = data.get("admission")
        if admission_id:
            IPDAdmission = django_apps.get_model("ipd", "IPDAdmission")
            admission = IPDAdmission.objects.filter(id=admission_id, is_active=True).first()
            if not admission:
                raise BusinessRuleViolation("Active IPD admission not found.")
            if getattr(admission, "patient_id", None) != patient.id:
                raise BusinessRuleViolation("IPD admission does not belong to the specified patient.")

        target_bed = self.get_object()
        with transaction.atomic():
            bed = Bed.objects.select_for_update().select_related("ward").get(pk=target_bed.pk)
            if bed.status != Bed.Status.AVAILABLE:
                raise BusinessRuleViolation(
                    f"Bed {bed.bed_number} cannot be allocated because its status is '{bed.status}'."
                )
            if getattr(patient, "hospital_id", None) and patient.hospital_id != bed.hospital_id:
                raise BusinessRuleViolation("Patient belongs to a different hospital.")

            now = timezone.now()
            BedAllocation.objects.filter(bed=bed, is_current=True).update(
                is_current=False,
                released_at=now,
            )
            allocation = BedAllocation.objects.create(
                hospital_id=bed.hospital_id,
                bed=bed,
                patient_id=patient.id,
                admission_id=admission_id,
                allocated_by=request.user,
                allocated_at=now,
                transfer_reason=data.get("transfer_reason", ""),
                is_current=True,
            )
            bed.status = Bed.Status.OCCUPIED
            bed.save(update_fields=["status", "updated_at"])

        return Response(
            {
                "bed": BedSerializer(bed).data,
                "allocation": BedAllocationSerializer(allocation).data,
            },
            status=status.HTTP_200_OK,
        )

    @action(detail=True, methods=["post"])
    def release(self, request, pk=None):
        """Release an occupied/reserved bed, closing active allocation and moving to CLEANING or AVAILABLE."""
        input_serializer = BedReleaseSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        data = input_serializer.validated_data
        next_status = data["next_status"]

        target_bed = self.get_object()
        with transaction.atomic():
            bed = Bed.objects.select_for_update().select_related("ward").get(pk=target_bed.pk)
            current_allocations = BedAllocation.objects.filter(bed=bed, is_current=True)
            if bed.status not in {Bed.Status.OCCUPIED, Bed.Status.RESERVED} and not current_allocations.exists():
                raise BusinessRuleViolation(
                    f"Bed {bed.bed_number} cannot be released from status '{bed.status}'."
                )

            now = timezone.now()
            update_kwargs = {"is_current": False, "released_at": now}
            if data.get("transfer_reason"):
                update_kwargs["transfer_reason"] = data["transfer_reason"]
            current_allocations.update(**update_kwargs)

            bed.status = next_status
            bed.save(update_fields=["status", "updated_at"])

        return Response(BedSerializer(bed).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=["post"])
    def mark_clean(self, request, pk=None):
        """Transition a bed from CLEANING to AVAILABLE."""
        target_bed = self.get_object()
        with transaction.atomic():
            bed = Bed.objects.select_for_update().select_related("ward").get(pk=target_bed.pk)
            if bed.status != Bed.Status.CLEANING:
                raise BusinessRuleViolation(
                    f"Bed {bed.bed_number} must be in CLEANING status to mark clean (current: '{bed.status}')."
                )
            bed.status = Bed.Status.AVAILABLE
            bed.save(update_fields=["status", "updated_at"])
        return Response(BedSerializer(bed).data, status=status.HTTP_200_OK)

    @action(detail=False, methods=["get"])
    def occupancy_summary(self, request):
        """Return hospital bed occupancy totals and breakdown by ward."""
        bed_qs = self.get_queryset()
        ward_id = request.query_params.get("ward")
        if ward_id:
            bed_qs = bed_qs.filter(ward_id=ward_id)

        ward_rows = (
            bed_qs.values("ward_id", "ward__code", "ward__name", "ward__ward_type", "ward__total_beds")
            .annotate(
                registered_beds=Count("id"),
                available=Count("id", filter=Q(status=Bed.Status.AVAILABLE)),
                occupied=Count("id", filter=Q(status=Bed.Status.OCCUPIED)),
                reserved=Count("id", filter=Q(status=Bed.Status.RESERVED)),
                cleaning=Count("id", filter=Q(status=Bed.Status.CLEANING)),
                maintenance=Count("id", filter=Q(status=Bed.Status.MAINTENANCE)),
            )
            .order_by("ward__name")
        )

        by_ward = []
        total_beds = 0
        available_beds = 0
        occupied_beds = 0
        reserved_beds = 0
        cleaning_beds = 0
        maintenance_beds = 0

        for row in ward_rows:
            reg = row["registered_beds"]
            occ = row["occupied"]
            total_beds += reg
            available_beds += row["available"]
            occupied_beds += occ
            reserved_beds += row["reserved"]
            cleaning_beds += row["cleaning"]
            maintenance_beds += row["maintenance"]
            by_ward.append(
                {
                    "ward_id": str(row["ward_id"]),
                    "ward_code": row["ward__code"],
                    "ward_name": row["ward__name"],
                    "ward_type": row["ward__ward_type"],
                    "declared_total_beds": row["ward__total_beds"],
                    "registered_beds": reg,
                    "available": row["available"],
                    "occupied": occ,
                    "reserved": row["reserved"],
                    "cleaning": row["cleaning"],
                    "maintenance": row["maintenance"],
                    "occupancy_rate": round((occ / reg) * 100, 2) if reg else 0.0,
                }
            )

        return Response(
            {
                "total_beds": total_beds,
                "available_beds": available_beds,
                "occupied_beds": occupied_beds,
                "reserved_beds": reserved_beds,
                "cleaning_beds": cleaning_beds,
                "maintenance_beds": maintenance_beds,
                "occupancy_rate": round((occupied_beds / total_beds) * 100, 2) if total_beds else 0.0,
                "by_ward": by_ward,
            }
        )

    @action(detail=True, methods=["post"])
    def transfer(self, request, pk=None):
        """Atomically transfer an occupied bed's patient to a target_bed."""
        source_bed = self.get_object()
        target_bed_id = request.data.get("target_bed")
        if not target_bed_id:
            raise BusinessRuleViolation("'target_bed' ID is required.")
        reason = request.data.get("transfer_reason", "")
        result = transfer_patient_bed(
            source_bed_id=str(source_bed.id),
            target_bed_id=str(target_bed_id),
            actor=request.user,
            transfer_reason=reason,
        )
        return Response(result, status=status.HTTP_200_OK)


class BedAllocationViewSet(HospitalTenantQuerysetMixin, viewsets.ModelViewSet):
    """Bed allocation history and active assignments."""

    queryset = BedAllocation.objects.select_related(
        "hospital",
        "bed",
        "bed__ward",
        "patient",
        "admission",
        "allocated_by",
    ).all()
    serializer_class = BedAllocationSerializer
    allowed_roles = FRONT_DESK_ROLES
    read_roles = FRONT_DESK_ROLES | {ROLE_PATIENT}
    search_fields = ["bed__bed_number", "bed__ward__name", "transfer_reason"]
    filterset_fields = ["bed", "bed__ward", "patient", "admission", "is_current", "hospital"]
    ordering_fields = ["allocated_at", "released_at", "created_at"]

    def perform_create(self, serializer):
        bed = serializer.validated_data["bed"]
        serializer.save(
            hospital_id=bed.hospital_id,
            allocated_by=self.request.user,
        )
