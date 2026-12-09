"""Programmatic RBAC capability matrix exporter across MediCore's 10 roles and 22 apps."""
from __future__ import annotations

from typing import Any

from apps.accounts.models import RolePermissionPolicy, UserRole

MODULE_ACCESS_MATRIX: list[dict[str, Any]] = [
    {"module": "hospitals", "read": ["super_admin", "hospital_admin", "doctor", "nurse", "receptionist", "pharmacist", "lab_tech", "accountant", "hr_manager", "patient"], "write": ["super_admin", "hospital_admin"]},
    {"module": "accounts", "read": ["super_admin", "hospital_admin"], "write": ["super_admin", "hospital_admin"]},
    {"module": "patients", "read": ["super_admin", "hospital_admin", "doctor", "nurse", "receptionist", "patient"], "write": ["super_admin", "hospital_admin", "doctor", "nurse", "receptionist"]},
    {"module": "emr", "read": ["super_admin", "hospital_admin", "doctor", "nurse", "pharmacist", "lab_tech", "patient"], "write": ["super_admin", "hospital_admin", "doctor", "nurse"]},
    {"module": "doctors", "read": ["super_admin", "hospital_admin", "doctor", "nurse", "receptionist", "patient"], "write": ["super_admin", "hospital_admin", "doctor"]},
    {"module": "appointments", "read": ["super_admin", "hospital_admin", "doctor", "nurse", "receptionist", "patient"], "write": ["super_admin", "hospital_admin", "doctor", "nurse", "receptionist", "patient"]},
    {"module": "opd", "read": ["super_admin", "hospital_admin", "doctor", "nurse", "receptionist"], "write": ["super_admin", "hospital_admin", "doctor", "nurse", "receptionist"]},
    {"module": "ipd", "read": ["super_admin", "hospital_admin", "doctor", "nurse"], "write": ["super_admin", "hospital_admin", "doctor", "nurse"]},
    {"module": "emergency", "read": ["super_admin", "hospital_admin", "doctor", "nurse", "receptionist"], "write": ["super_admin", "hospital_admin", "doctor", "nurse", "receptionist"]},
    {"module": "wards", "read": ["super_admin", "hospital_admin", "doctor", "nurse", "receptionist", "patient"], "write": ["super_admin", "hospital_admin", "doctor", "nurse", "receptionist"]},
    {"module": "nursing", "read": ["super_admin", "hospital_admin", "doctor", "nurse"], "write": ["super_admin", "hospital_admin", "nurse", "doctor"]},
    {"module": "pharmacy", "read": ["super_admin", "hospital_admin", "pharmacist", "doctor", "nurse", "patient"], "write": ["super_admin", "hospital_admin", "pharmacist", "doctor"]},
    {"module": "laboratory", "read": ["super_admin", "hospital_admin", "lab_tech", "doctor", "nurse", "patient"], "write": ["super_admin", "hospital_admin", "lab_tech", "doctor"]},
    {"module": "radiology", "read": ["super_admin", "hospital_admin", "lab_tech", "doctor", "nurse", "patient"], "write": ["super_admin", "hospital_admin", "lab_tech", "doctor"]},
    {"module": "billing", "read": ["super_admin", "hospital_admin", "accountant", "receptionist", "patient"], "write": ["super_admin", "hospital_admin", "accountant", "receptionist"]},
    {"module": "insurance", "read": ["super_admin", "hospital_admin", "accountant", "receptionist"], "write": ["super_admin", "hospital_admin", "accountant"]},
    {"module": "inventory", "read": ["super_admin", "hospital_admin", "pharmacist", "accountant", "hr_manager"], "write": ["super_admin", "hospital_admin", "pharmacist"]},
    {"module": "hr", "read": ["super_admin", "hospital_admin", "hr_manager", "accountant"], "write": ["super_admin", "hospital_admin", "hr_manager"]},
    {"module": "surgery", "read": ["super_admin", "hospital_admin", "doctor", "nurse"], "write": ["super_admin", "hospital_admin", "doctor", "nurse"]},
    {"module": "notifications", "read": ["super_admin", "hospital_admin", "doctor", "nurse", "receptionist", "pharmacist", "lab_tech", "accountant", "hr_manager", "patient"], "write": ["super_admin", "hospital_admin"]},
    {"module": "audit", "read": ["super_admin", "hospital_admin"], "write": ["super_admin", "hospital_admin"]},
    {"module": "analytics", "read": ["super_admin", "hospital_admin", "doctor", "nurse", "receptionist", "pharmacist", "lab_tech", "accountant", "hr_manager"], "write": ["super_admin", "hospital_admin", "accountant", "hr_manager"]},
]


def build_effective_rbac_matrix() -> dict[str, Any]:
    """Return full 10-role x 22-module matrix merged with any RolePermissionPolicy rows."""
    roles = [r.value for r in UserRole]
    custom_list = list(
        RolePermissionPolicy.objects.values(
            "role", "module_name", "can_view", "can_create", "can_update", "can_delete"
        )
    )

    override_map = {(p["role"], p["module_name"]): p for p in custom_list}
    rows = []
    for entry in MODULE_ACCESS_MATRIX:
        mod = entry["module"]
        role_caps = {}
        for role in roles:
            ov = override_map.get((role, mod))
            if ov:
                role_caps[role] = {
                    "view": bool(ov["can_view"]),
                    "write": bool(ov["can_create"] or ov["can_update"]),
                    "delete": bool(ov["can_delete"]),
                    "customized": True,
                }
            else:
                role_caps[role] = {
                    "view": role in entry["read"],
                    "write": role in entry["write"],
                    "delete": role in {"super_admin", "hospital_admin"} and role in entry["write"],
                    "customized": False,
                }
        rows.append({"module": mod, "capabilities": role_caps})

    return {
        "roles": roles,
        "modules_count": len(rows),
        "custom_overrides_applied": len(custom_list),
        "matrix": rows,
    }
