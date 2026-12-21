"""Old paths and names stay out of current files (Adrie rename PR 1, 2a, 3 and 4a)."""

import re
import subprocess
from functools import cache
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
    # PR 3: the images keep their code in /opt/adrie, owned by the user adrie.
    r"|/(opt|home)/thoth\b|\bthoth:thoth\b|\bUSER thoth\b"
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


@cache  # one walk of the tree for every test in this module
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


# The only current files that may still name a THOTH_ setting: the old-name fallbacks (PR 2a).
THOTH_SETTING_FALLBACKS = {
    "BLUEPRINT.md",  # names a retired script, scripts/setup_THOTH_news.bat
    "Dockerfile.web",
    "compose.local.yml",
    "compose.local.providers.yml",
    "compose.local.renderer.yml",
    "compose.local.web.yml",
    "control-plane/pyproject.toml",
    "control-plane/src/adrie_control_plane/config.py",
    "control-plane/src/adrie_control_plane/operations/provider_preflight.py",
    "dashboard/vite.auth.ts",
    "docs/README.md",
    "docs/control-plane.md",
    "docs/operations/local-docker.md",
    "renderer/src/config.ts",
    "renderer/src/server.ts",
    "scripts/ops/captcha-outcomes.sh",
    "scripts/ops/deploy-local.sh",
}


def _is_test(name: str) -> bool:
    return "/tests/" in name or name.endswith((".test.ts", ".test.tsx"))


def test_no_current_file_names_an_old_task_queue() -> None:
    # The worker builds the old names from the new ones, for the runs started before PR 3.
    old = re.compile(r"\bthoth-(control-plane|prompt-proposals|style-harness)\b")
    hits = []
    for name in _files():
        if name.startswith(HISTORY) or _is_test(name):
            continue
        try:
            text = (ROOT / name).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        if old.search(text):
            hits.append(name)
    assert hits == []


def test_scratch_folders_and_page_markers_are_named_adrie() -> None:
    # Folder prefixes like "thoth-media-" and markers a page script sets, like data-thoth-card.
    old = re.compile(
        r"data-thoth|__thoth|[\"']thoth-[a-z-]+-\*?[\"']|thoth-no-card|thoth_\w+_scope"
    )
    hits = []
    for name in _files():
        if not name.startswith(("control-plane/src/", "renderer/src/")) or _is_test(name):
            continue
        text = (ROOT / name).read_text(encoding="utf-8")
        hits += [
            f"{name}:{number}"
            for number, line in enumerate(text.splitlines(), 1)
            if old.search(line)
        ]
    assert hits == []


def test_no_current_file_reads_a_thoth_setting() -> None:
    hits = []
    for name in _files():
        if name.startswith(HISTORY) or name in THOTH_SETTING_FALLBACKS or _is_test(name):
            continue
        try:
            text = (ROOT / name).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        if "THOTH_" in text:
            hits.append(name)
    assert hits == []
