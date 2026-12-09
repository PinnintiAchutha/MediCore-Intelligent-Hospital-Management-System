"""Structured error handling and domain exceptions for MediCore."""
from __future__ import annotations

import logging
from typing import Any

from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger(__name__)


class BusinessRuleViolation(APIException):
    """Raised when a healthcare workflow violates a domain invariant."""

    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "Operation violates a clinical or operational rule."
    default_code = "business_rule_violation"


def custom_exception_handler(exc: Exception, context: dict[str, Any]) -> Response | None:
    """Normalize DRF and Django validation errors into a uniform JSON shape."""
    if isinstance(exc, DjangoValidationError):
        detail = exc.message_dict if hasattr(exc, "message_dict") else exc.messages
        return Response(
            {"error": True, "code": "validation_error", "detail": detail},
            status=status.HTTP_400_BAD_REQUEST,
        )

    response = exception_handler(exc, context)
    if response is not None:
        return Response(
            {
                "error": True,
                "status_code": response.status_code,
                "detail": response.data,
            },
            status=response.status_code,
            headers=response.headers,
        )

    logger.exception("Unhandled API exception: %s", exc)
    return None
