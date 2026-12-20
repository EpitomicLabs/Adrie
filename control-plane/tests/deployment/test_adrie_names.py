"""Old paths and names stay out of current files (Adrie rename PR 1 and PR 4a)."""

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
    # PR 4a: the local stack's files and modules lost their "stage1" names.
    r"|compose\.stage1\.(local|providers|renderer|web)\.yml"
    r"|\.env\.stage1\.(local|providers)\.example|deploy-stage1\.sh|preview-stage1"
    r"|stage1-local-docker\.md|\bstage1_(local|provider)_preflight\b|\bstage1\.(ci|dast)\.env\b"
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


def test_no_current_file_is_named_stage1() -> None:
    # The TikTok soak keeps its name until the final soak has run (plan 2026-12-20, PR 4a).
    named = [
        name
        for name in _files()
        if "stage1" in name.rsplit("/", 1)[-1]
        and not name.startswith(HISTORY)
        and "tiktok-stage1-soak" not in name
    ]
    assert named == []
