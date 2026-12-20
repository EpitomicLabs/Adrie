"""Old paths and the old package name stay out of current files (Adrie rename PR 1)."""

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HISTORY = (
    "CHANGELOG.md",
    "docs/superpowers/",
    "docs/history/",
    "docs/adr/",
    "docs/research/",
    "docs/ROADMAP.md",
    "docs/history/python-scout-migration-roadmap.md",
)
OLD = re.compile(
    r"(?<![\w/-])(?:\.\./)*python/(src|tests|migrations|pyproject\.toml|uv\.lock|openapi\.json|README\.md)"
    r"|\bthoth_control_plane\b"
)
# Skipped when git cannot list files (a Windows worktree read from WSL): generated and local trees.
LOCAL = {
    ".git",
    "node_modules",
    ".venv",
    "dist",
    ".e2e",
    "graphify-out",
    ".superpowers",
    ".codegraph",
    ".serena",
    "reports",
    "research_notes",
    "__pycache__",
    ".pytest_cache",
}


def _files() -> list[str]:
    listed = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True)
    if listed.returncode == 0:
        return listed.stdout.splitlines()
    return [
        path.relative_to(ROOT).as_posix()
        for path in ROOT.rglob("*")
        if path.is_file() and not LOCAL & set(path.relative_to(ROOT).parts)
    ]


def test_old_paths_and_package_name_stay_out_of_current_files() -> None:
    files = _files()
    hits = []
    for name in files:
        if name.startswith(HISTORY) or name == "control-plane/tests/deployment/test_adrie_names.py":
            continue
        try:
            text = (ROOT / name).read_text(encoding="utf-8")
        except (UnicodeDecodeError, FileNotFoundError, IsADirectoryError):
            continue
        hits += [
            f"{name}:{number}"
            for number, line in enumerate(text.splitlines(), 1)
            if OLD.search(line)
        ]
    assert not hits, f"{len(hits)} old names left: " + ", ".join(hits[:40])
