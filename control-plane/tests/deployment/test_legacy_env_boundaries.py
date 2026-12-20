"""Deployed env files keep their THOTH_ names until the operator edits them (rename PR 2a)."""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
COMPOSE_FILES = (
    "compose.local.yml",
    "compose.local.providers.yml",
    "compose.local.renderer.yml",
    "compose.local.web.yml",
)
INTERPOLATION = re.compile(r"\$\{(ADRIE_[A-Z0-9_]+)(:[-?])")


def _old(name: str) -> str:
    if name.startswith("ADRIE_LOCAL_"):
        return "THOTH_STAGE1_" + name[len("ADRIE_LOCAL_") :]
    return "THOTH_" + name[len("ADRIE_") :]


@pytest.mark.parametrize("compose_file", COMPOSE_FILES)
def test_every_compose_interpolation_falls_back_to_the_old_name(compose_file: str) -> None:
    text = (ROOT / compose_file).read_text(encoding="utf-8")
    for match in INTERPOLATION.finditer(text):
        name, operator = match.groups()
        if operator == ":-" and text.startswith("${" + _old(name), match.end()):
            continue
        pytest.fail(f"{compose_file}: ${{{name}{operator}…}} has no {_old(name)} fallback")


@pytest.mark.skipif(shutil.which("docker") is None, reason="docker is not installed")
def test_compose_resolves_the_same_from_old_or_new_names(tmp_path: Path) -> None:
    example = (ROOT / ".env.local.example").read_text(encoding="utf-8")
    renamed = re.sub(r"^ADRIE_[A-Z0-9_]+", lambda m: _old(m.group(0)), example, flags=re.M)
    assert renamed != example
    outputs = []
    for name, content in (("new.env", example), ("old.env", renamed)):
        env_file = tmp_path / name
        env_file.write_text(content, encoding="utf-8")
        command = [
            "docker",
            "compose",
            "--project-directory",
            str(ROOT),
            "--env-file",
            str(env_file),
        ]
        for compose_file in (
            "compose.local.yml",
            "compose.local.renderer.yml",
            "compose.local.web.yml",
        ):
            command += ["-f", str(ROOT / compose_file)]
        result = subprocess.run([*command, "config"], capture_output=True, text=True, check=True)
        outputs.append(result.stdout)
    assert outputs[0] == outputs[1]


def test_web_build_accepts_old_origin_args() -> None:
    dockerfile = (ROOT / "Dockerfile.web").read_text(encoding="utf-8")
    for name in ("SITE_ORIGIN", "PREVIEW_FRAME_ORIGIN"):
        assert re.search(rf"^ARG ADRIE_{name}$", dockerfile, re.M), name
        assert re.search(rf"^ARG THOTH_{name}=\S+", dockerfile, re.M), name
        assert f"${{ADRIE_{name}:-$THOTH_{name}}}" in dockerfile


def test_deploy_script_reads_new_then_old_names() -> None:
    script = (ROOT / "scripts" / "ops" / "deploy-local.sh").read_text(encoding="utf-8")
    for name in ("ADRIE_IMAGE", "ADRIE_LOCAL_PROVIDER_ENV_FILE", "ADRIE_LOCAL_DATA_ROOT"):
        assert f"value {name} {_old(name)}" in script, name
