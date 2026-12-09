"""Django management command to perform safe SQLite or PostgreSQL backups with SHA-256 manifest."""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import subprocess
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


class Command(BaseCommand):
    help = "Create a timestamped database backup in backend/backups/ with a SHA-256 checksum manifest."

    def add_arguments(self, parser):
        parser.add_argument(
            "--output-dir",
            type=str,
            default="",
            help="Optional directory path to store backups (defaults to backend/backups/).",
        )

    def handle(self, *args, **options):
        db_cfg = settings.DATABASES["default"]
        engine = db_cfg.get("ENGINE", "")
        timestamp = timezone.now().strftime("%Y%m%d_%H%M%S")

        output_dir = (
            Path(options["output_dir"])
            if options["output_dir"]
            else Path(settings.BASE_DIR) / "backups"
        )
        output_dir.mkdir(parents=True, exist_ok=True)

        if "sqlite3" in engine:
            db_path = Path(str(db_cfg["NAME"]))
            if not db_path.exists():
                raise CommandError(f"SQLite database file not found at {db_path}")
            backup_path = output_dir / f"medicore_sqlite_{timestamp}.sqlite3"
            src_conn = sqlite3.connect(str(db_path))
            dst_conn = sqlite3.connect(str(backup_path))
            try:
                src_conn.backup(dst_conn)
            finally:
                dst_conn.close()
                src_conn.close()
            db_label = str(db_path.name)
            engine_label = "sqlite3"
        elif "postgresql" in engine or "postgis" in engine:
            backup_path = output_dir / f"medicore_pg_{timestamp}.dump"
            env = os.environ.copy()
            if db_cfg.get("PASSWORD"):
                env["PGPASSWORD"] = str(db_cfg["PASSWORD"])
            cmd = [
                "pg_dump",
                "--format=custom",
                "--no-owner",
                "--no-privileges",
                f"--file={backup_path}",
            ]
            if db_cfg.get("HOST"):
                cmd.extend(["--host", str(db_cfg["HOST"])])
            if db_cfg.get("PORT"):
                cmd.extend(["--port", str(db_cfg["PORT"])])
            if db_cfg.get("USER"):
                cmd.extend(["--username", str(db_cfg["USER"])])
            cmd.append(str(db_cfg["NAME"]))

            try:
                subprocess.run(cmd, env=env, check=True, capture_output=True, text=True)
            except FileNotFoundError as exc:
                raise CommandError("pg_dump binary was not found on PATH.") from exc
            except subprocess.CalledProcessError as exc:
                raise CommandError(f"pg_dump failed: {exc.stderr}") from exc
            db_label = str(db_cfg.get("NAME", "medicore"))
            engine_label = "postgresql"
        else:
            raise CommandError(f"Unsupported database engine for backup: {engine}")

        checksum = _sha256_file(backup_path)
        size_bytes = backup_path.stat().st_size
        entry = {
            "filename": backup_path.name,
            "path": str(backup_path),
            "engine": engine_label,
            "database": db_label,
            "size_bytes": size_bytes,
            "sha256": checksum,
            "created_at": timezone.now().isoformat(),
        }

        manifest_path = output_dir / f"manifest_{timestamp}.json"
        manifest_path.write_text(json.dumps(entry, indent=2), encoding="utf-8")

        index_path = output_dir / "backup_manifest.json"
        history = []
        if index_path.exists():
            try:
                loaded = json.loads(index_path.read_text(encoding="utf-8"))
                if isinstance(loaded, list):
                    history = loaded
            except json.JSONDecodeError:
                history = []
        history.append(entry)
        index_path.write_text(json.dumps(history, indent=2), encoding="utf-8")

        self.stdout.write(
            self.style.SUCCESS(
                f"Backup created: {backup_path} ({size_bytes} bytes, sha256={checksum[:16]}...)"
            )
        )
        self.stdout.write(self.style.SUCCESS(f"Manifest written: {manifest_path}"))
