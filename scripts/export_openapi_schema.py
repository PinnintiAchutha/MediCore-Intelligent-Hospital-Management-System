"""CLI utility to export MediCore OpenAPI 3.0 JSON schema deterministically."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT / "backend"


def generate_openapi_schema_dict() -> dict:
    """Bootstrap Django in test settings and render drf-spectacular OpenAPI schema."""
    if str(BACKEND_DIR) not in sys.path:
        sys.path.insert(0, str(BACKEND_DIR))
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.test")

    import django

    django.setup()
    from drf_spectacular.generators import SchemaGenerator

    generator = SchemaGenerator()
    return generator.get_schema(request=None, public=True)


def main() -> int:
    schema = generate_openapi_schema_dict()
    paths = schema.get("paths", {})
    out_file = ROOT / "docs" / "openapi.json"
    out_file.write_text(json.dumps(schema, indent=2), encoding="utf-8")
    print(f"Exported OpenAPI schema with {len(paths)} API paths to {out_file}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
