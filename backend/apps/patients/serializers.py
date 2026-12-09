"""Serializers for Patient Demographics and Patient Documents."""
from __future__ import annotations

from common.encryption import encrypt_value, mask_sensitive
from common.permissions import ROLE_SUPER_ADMIN
from common.validators import validate_uploaded_file
from rest_framework import serializers

from apps.patients.models import Patient, PatientDocument


class PatientSerializer(serializers.ModelSerializer):
    """Serializer for Patient records with encrypted national ID handling."""

    hospital_name = serializers.CharField(source="hospital.name", read_only=True)
    full_name = serializers.CharField(read_only=True)
    age = serializers.IntegerField(read_only=True)
    mrn = serializers.CharField(required=False, allow_blank=True, max_length=32)
    national_id = serializers.CharField(write_only=True, required=False, allow_blank=True)
    masked_national_id = serializers.SerializerMethodField()

    class Meta:
        model = Patient
        fields = [
            "id",
            "hospital",
            "hospital_name",
            "mrn",
            "user",
            "first_name",
            "last_name",
            "full_name",
            "date_of_birth",
            "age",
            "gender",
            "blood_group",
            "phone",
            "email",
            "address",
            "city",
            "emergency_contact_name",
            "emergency_contact_phone",
            "national_id",
            "masked_national_id",
            "insurance_member_id",
            "marital_status",
            "occupation",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "hospital",
            "full_name",
            "age",
            "masked_national_id",
            "created_at",
            "updated_at",
        ]

    def get_masked_national_id(self, obj: Patient) -> str:
        return mask_sensitive(obj.national_id_encrypted)

    def validate_mrn(self, value: str) -> str:
        return value.strip()

    def validate(self, attrs):
        attrs = super().validate(attrs)
        request = self.context.get("request")
        view = self.context.get("view")

        hospital_id = None
        if self.instance is not None:
            hospital_id = self.instance.hospital_id
        elif view is not None and hasattr(view, "get_hospital_id"):
            hospital_id = view.get_hospital_id()
        elif request is not None and getattr(request, "user", None) and request.user.is_authenticated:
            hospital_id = request.user.hospital_id

        if self.instance is None and not hospital_id:
            raise serializers.ValidationError({"hospital": "Hospital is required for patient registration."})

        mrn = attrs.get("mrn")
        if mrn and hospital_id:
            qs = Patient.objects.filter(hospital_id=hospital_id, mrn=mrn)
            if self.instance is not None:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError(
                    {"mrn": "A patient with this MRN already exists in this hospital."}
                )

        linked_user = attrs.get("user")
        if linked_user and hospital_id and linked_user.hospital_id and linked_user.hospital_id != hospital_id:
            if not (request and (request.user.is_superuser or request.user.role == ROLE_SUPER_ADMIN)):
                raise serializers.ValidationError(
                    {"user": "Linked user account belongs to a different hospital."}
                )

        return attrs

    def create(self, validated_data):
        national_id = validated_data.pop("national_id", None)
        if national_id:
            validated_data["national_id_encrypted"] = encrypt_value(national_id)
        return super().create(validated_data)

    def update(self, instance, validated_data):
        if "national_id" in validated_data:
            national_id = validated_data.pop("national_id")
            validated_data["national_id_encrypted"] = encrypt_value(national_id) if national_id else ""
        return super().update(instance, validated_data)


class PatientDocumentSerializer(serializers.ModelSerializer):
    """Serializer for uploaded patient documents with file validation."""

    patient_name = serializers.CharField(source="patient.full_name", read_only=True)
    patient_mrn = serializers.CharField(source="patient.mrn", read_only=True)
    uploaded_by_name = serializers.SerializerMethodField()

    class Meta:
        model = PatientDocument
        fields = [
            "id",
            "hospital",
            "patient",
            "patient_name",
            "patient_mrn",
            "document_type",
            "title",
            "file",
            "ocr_extracted_text",
            "ai_classified_category",
            "uploaded_by",
            "uploaded_by_name",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "hospital", "uploaded_by", "created_at", "updated_at"]

    def get_uploaded_by_name(self, obj: PatientDocument) -> str:
        if not obj.uploaded_by:
            return ""
        return obj.uploaded_by.get_full_name() or obj.uploaded_by.email

    def validate_file(self, value):
        validate_uploaded_file(value)
        return value

    def validate_patient(self, patient: Patient) -> Patient:
        request = self.context.get("request")
        if request and getattr(request, "user", None) and request.user.is_authenticated:
            user = request.user
            if not (user.is_superuser or user.role == ROLE_SUPER_ADMIN):
                if user.hospital_id and patient.hospital_id != user.hospital_id:
                    raise serializers.ValidationError("Patient belongs to a different hospital.")
        return patient
