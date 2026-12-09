"""Verification tests for OpenAPI schema serialization and endpoint documentation completeness."""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from drf_spectacular.generators import SchemaGenerator

pytestmark = pytest.mark.django_db


def test_generated_openapi_schema_has_all_domain_tags_and_valid_json(tmp_path: Path):
    schema = SchemaGenerator().get_schema(request=None, public=True)
    assert "openapi" in schema
    assert "paths" in schema
    paths = schema["paths"]
    assert len(paths) >= 120

    serialized = json.dumps(schema)
    out = tmp_path / "openapi.json"
    out.write_text(serialized, encoding="utf-8")
    reloaded = json.loads(out.read_text(encoding="utf-8"))
    assert len(reloaded["paths"]) == len(paths)

    expected_prefixes = (
        "/api/v1/auth/",
        "/api/v1/hospitals/",
        "/api/v1/patients/",
        "/api/v1/emr/",
        "/api/v1/doctors/",
        "/api/v1/appointments/",
        "/api/v1/pharmacy/",
        "/api/v1/laboratory/",
        "/api/v1/billing/",
        "/api/v1/hr/",
        "/api/v1/analytics/",
    )
    for prefix in expected_prefixes:
        assert any(p.startswith(prefix) for p in paths), f"Missing OpenAPI prefix: {prefix}"
