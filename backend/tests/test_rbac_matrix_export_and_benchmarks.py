"""Tests for programmatic RBAC capability matrix export and SQL latency benchmark suite."""
from __future__ import annotations

import io
import json

import pytest
from apps.accounts.models import RolePermissionPolicy, UserRole
from apps.accounts.rbac_matrix import build_effective_rbac_matrix
from apps.analytics.management.commands.run_api_benchmarks import run_benchmark_suite
from django.core.management import call_command

pytestmark = pytest.mark.django_db


def test_rbac_matrix_builder_covers_all_10_roles_and_custom_overrides(hospital):
    base = build_effective_rbac_matrix()
    assert base["modules_count"] == 22
    assert len(base["roles"]) == 10
    assert base["custom_overrides_applied"] == 0

    RolePermissionPolicy.objects.create(
        role=UserRole.RECEPTIONIST,
        module_name="inventory",
        can_view=True,
        can_create=False,
        can_update=False,
        can_delete=False,
    )
    updated = build_effective_rbac_matrix()
    assert updated["custom_overrides_applied"] == 1
    inv_row = next(r for r in updated["matrix"] if r["module"] == "inventory")
    assert inv_row["capabilities"]["receptionist"]["view"] is True
    assert inv_row["capabilities"]["receptionist"]["customized"] is True


def test_rbac_matrix_api_endpoint_and_benchmark_command(auth_client_for, hospital, patient):
    admin = auth_client_for(UserRole.HOSPITAL_ADMIN, hospital)
    res = admin.get("/api/v1/auth/rbac-matrix/")
    assert res.status_code == 200
    assert res.data["modules_count"] == 22

    # Non-admin role cannot inspect global matrix policy config
    nurse = auth_client_for(UserRole.NURSE, hospital)
    assert nurse.get("/api/v1/auth/rbac-matrix/").status_code == 403

    bench = run_benchmark_suite()
    assert bench["total_elapsed_ms"] >= 0.0
    assert len(bench["workloads"]) == 5

    cli_out = io.StringIO()
    call_command("run_api_benchmarks", json=True, stdout=cli_out)
    parsed = json.loads(cli_out.getvalue())
    assert "patients_list_prefetch" in parsed["workloads"]
