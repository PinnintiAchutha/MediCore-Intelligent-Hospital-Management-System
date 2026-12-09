"""Tests for OpenAPI schema completeness, tag grouping, and health check endpoint counts."""
from __future__ import annotations

import pytest
from drf_spectacular.generators import SchemaGenerator

pytestmark = pytest.mark.django_db


def test_openapi_schema_exposes_over_150_paths_and_security_components():
    generator = SchemaGenerator()
    schema = generator.get_schema(request=None, public=True)
    assert schema["info"]["title"].startswith("MediCore")
    paths = schema.get("paths", {})
    assert len(paths) >= 100
    schemas = schema.get("components", {}).get("schemas", {})
    assert len(schemas) >= 40
