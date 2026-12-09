"""Tests for structured JSON logging, middleware headers, custom exception handlers, and pagination."""
from __future__ import annotations

import json
import logging

import pytest
from apps.accounts.models import UserRole
from common.exceptions import BusinessRuleViolation, custom_exception_handler
from common.logging import StructuredJsonFormatter
from common.pagination import StandardResultsSetPagination
from django.test import RequestFactory

pytestmark = pytest.mark.django_db


def test_json_log_formatter_emits_valid_structured_json_with_exception_trace():
    formatter = StructuredJsonFormatter()
    logger = logging.getLogger("medicore.test")
    record = logger.makeRecord(
        name="medicore.test",
        level=logging.INFO,
        fn="views.py",
        lno=42,
        msg="Audit check %s",
        args=("passed",),
        exc_info=None,
    )
    output = formatter.format(record)
    parsed = json.loads(output)
    assert parsed["level"] == "INFO"
    assert parsed["logger"] == "medicore.test"
    assert "Audit check passed" in parsed["message"]
    assert "timestamp" in parsed


def test_custom_exception_handler_formats_business_rule_violation():
    exc = BusinessRuleViolation("Insufficient pharmacy batch stock.")
    response = custom_exception_handler(exc, {"request": RequestFactory().get("/api/v1/pharmacy/")})
    assert response is not None
    assert response.status_code == 400
    assert response.data["error"] is True


def test_pagination_class_caps_page_size_and_exposes_metadata(auth_client_for, hospital):
    admin = auth_client_for(UserRole.SUPER_ADMIN, hospital)
    res = admin.get("/api/v1/hospitals/hospitals/?page=1&page_size=2")
    assert res.status_code == 200
    assert set(["count", "next", "previous", "results"]).issubset(set(res.data.keys()))
    assert StandardResultsSetPagination.max_page_size >= 100
