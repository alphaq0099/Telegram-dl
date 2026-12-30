"""CI invariant ratchet script (stdlib only).

Fails with exit code 1 if any architectural invariant is violated:
1. Any .py file outside utils/archive.py and tests/ calls `sqlite3.connect(`.
2. Any .py file outside utils/config.py defines `def update_config(` or `def save_config(`.
3. Any .py file contains hardcoded `V1.0.0`.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

SKIP_DIRS = {
    ".git",
    ".github",
    ".pytest_cache",
    ".ruff_cache",
    ".venv",
    "ENV",
    "__pycache__",
    "build",
    "dist",
    "downloads",
    "venv",
}

SELF_REL = "scripts/check_invariants.py"
SQLITE_ALLOWLIST = {"utils/archive.py"}
CONFIG_DEF_ALLOWLIST = {"utils/config.py"}


def iter_python_files(root: Path):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for filename in sorted(filenames):
            if filename.endswith(".py"):
                yield Path(dirpath) / filename


def check_file(path: Path, root: Path) -> list[str]:
    rel = path.relative_to(root).as_posix()
    if rel == SELF_REL:
        return []

    in_tests = rel.startswith("tests/")
    violations: list[str] = []

    try:
        content = path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        return [f"{rel}: failed to read file ({exc})"]

    for lineno, line in enumerate(content.splitlines(), start=1):
        # Rule 1: sole SQLite connection owner
        if (
            "sqlite3.connect(" in line
            and rel not in SQLITE_ALLOWLIST
            and not in_tests
        ):
            violations.append(
                f"{rel}:{lineno}: direct sqlite3.connect() outside utils/archive.py"
            )

        # Rule 2: sole config writer owner
        if rel not in CONFIG_DEF_ALLOWLIST:
            stripped = line.lstrip()
            if stripped.startswith("def update_config("):
                violations.append(
                    f"{rel}:{lineno}: duplicate def update_config() outside utils/config.py"
                )
            if stripped.startswith("def save_config("):
                violations.append(
                    f"{rel}:{lineno}: duplicate def save_config() outside utils/config.py"
                )

        # Rule 3: no hardcoded V1.0.0 version typo
        if "V1.0.0" in line:
            violations.append(
                f"{rel}:{lineno}: hardcoded 'V1.0.0' found (use utils.config.APP_VERSION)"
            )

    return violations


def main() -> int:
    violations: list[str] = []
    for py_file in iter_python_files(REPO_ROOT):
        violations.extend(check_file(py_file, REPO_ROOT))

    if violations:
        print(f"Invariant check FAILED ({len(violations)} violation(s)):")
        for item in violations:
            print(f"  - {item}")
        return 1

    print("Invariant check PASSED (0 violations).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
