"""Base abstract models for MediCore multi-hospital enterprise schema."""
from __future__ import annotations

import uuid

from django.db import models


class TimeStampedModel(models.Model):
    """Abstract base model with UUID primary key, timestamps, and soft-active flag."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        abstract = True
        ordering = ["-created_at"]


class HospitalScopedModel(TimeStampedModel):
    """Abstract base model enforcing multi-hospital tenant scoping."""

    hospital = models.ForeignKey(
        "hospitals.Hospital",
        on_delete=models.CASCADE,
        related_name="%(app_label)s_%(class)s_records",
        db_index=True,
    )

    class Meta:
        abstract = True
        ordering = ["-created_at"]
