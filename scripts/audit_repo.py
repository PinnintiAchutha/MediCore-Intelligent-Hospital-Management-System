"""Repository metrics & architecture audit utility for MediCore."""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

CODE_EXTS = {".py", ".ts", ".tsx", ".js", ".jsx", ".css", ".html", ".yml", ".yaml", ".sql"}
SKIP_DIRS = {"node_modules", ".git", "__pycache__", "dist", ".pytest_cache", ".venv", "migrations", "backups"}


def count_loc(base_dir: Path) -> tuple[int, int, int]:
    """Return (files_count, raw_lines, non_empty_non_comment_loc)."""
    files = 0
    raw = 0
    meaningful = 0
    if not base_dir.exists():
        return 0, 0, 0
    for dirpath, dirnames, filenames in os.walk(base_dir):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fname in filenames:
            path = Path(dirpath) / fname
            if path.suffix.lower() not in CODE_EXTS:
                continue
            files += 1
            text = path.read_text(encoding="utf-8", errors="ignore")
            lines = text.splitlines()
            raw += len(lines)
            for line in lines:
                s = line.strip()
                if not s or s.startswith("#") or s.startswith("//"):
                    continue
                meaningful += 1
    return files, raw, meaningful


def main() -> None:
    b_files, b_raw, b_loc = count_loc(ROOT / "backend")
    a_files, a_raw, a_loc = count_loc(ROOT / "ai_service")
    f_files, f_raw, f_loc = count_loc(ROOT / "frontend")
    d_files, d_raw, d_loc = count_loc(ROOT / "docker")
    s_files, s_raw, s_loc = count_loc(ROOT / "scripts")
    total_loc = b_loc + a_loc + f_loc + d_loc + s_loc
    total_raw = b_raw + a_raw + f_raw + d_raw + s_raw

    print(f"Backend:  {b_files} files | {b_raw} raw | {b_loc} meaningful LOC")
    print(f"AI/ML:    {a_files} files | {a_raw} raw | {a_loc} meaningful LOC")
    print(f"Frontend: {f_files} files | {f_raw} raw | {f_loc} meaningful LOC")
    print(f"DevOps:   {d_files} files | {d_raw} raw | {d_loc} meaningful LOC")
    print(f"Scripts:  {s_files} files | {s_raw} raw | {s_loc} meaningful LOC")
    print(f"TOTAL:    {total_raw} raw | {total_loc} meaningful LOC")

    try:
        commits = subprocess.check_output(["git", "rev-list", "--count", "HEAD"], cwd=ROOT, text=True).strip()
        branches = subprocess.check_output(["git", "branch", "--list"], cwd=ROOT, text=True).splitlines()
        print(f"Git commits: {commits} | Local branches: {len(branches)}")
    except Exception as exc:
        print(f"Git check skipped: {exc}")


if __name__ == "__main__":
    main()
