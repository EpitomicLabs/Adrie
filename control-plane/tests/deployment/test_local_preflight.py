from pathlib import Path

import pytest
from typer.testing import CliRunner

from adrie_control_plane.cli import app
from adrie_control_plane.operations.local_preflight import (
    LocalPreflightError,
    check_local_environment,
    load_local_environment,
)

runner = CliRunner()

REPOSITORY_ROOT = Path("C:/Users/operator/checkouts/CLIPPER")
VALID_IMAGE = "ghcr.io/epitomiclabs/adrie@sha256:" + "a1" * 32

VALID_ENVIRONMENT = {
    "ADRIE_IMAGE": VALID_IMAGE,
    "ADRIE_LOCAL_DATA_ROOT": "/home/operator/thoth-stage1",
    "ADRIE_CONTROL_PLANE_API_KEY": "local-api-key",
    "ADRIE_POSTGRES_PASSWORD": "local-database-password",
    "ADRIE_EDITOR_POSTGRES_PASSWORD": "local-editor-database-password",
    "ADRIE_EDITOR_PREVIEW_SIGNING_KEY": "local-preview-signing-key",
    "ADRIE_MEDIA_S3_ACCESS_KEY": "local-media-access",
    "ADRIE_MEDIA_S3_SECRET_KEY": "local-media-secret-key",
}


def _environment(**overrides: str) -> dict[str, str]:
    return {**VALID_ENVIRONMENT, **overrides}


@pytest.mark.parametrize("image", [VALID_IMAGE, "ghcr.io/faallai/thoth@sha256:" + "a1" * 32])
def test_approved_environment_passes(image: str) -> None:
    check_local_environment(_environment(ADRIE_IMAGE=image), repository_root=REPOSITORY_ROOT)


@pytest.mark.parametrize(
    "image",
    [
        "ghcr.io/epitomiclabs/adrie:latest",
        "ghcr.io/epitomiclabs/adrie:sha-1c904a7",
        "ghcr.io/epitomiclabs/adrie",
        "ghcr.io/epitomiclabs/adrie@sha256:" + "A1" * 32,
        "ghcr.io/epitomiclabs/adrie@sha256:" + "a1" * 31,
        "ghcr.io/epitomiclabs/other@sha256:" + "a1" * 32,
        "docker.io/epitomiclabs/adrie@sha256:" + "a1" * 32,
        VALID_IMAGE + " extra",
        "",
    ],
)
def test_mutable_or_malformed_image_is_rejected(image: str) -> None:
    with pytest.raises(LocalPreflightError):
        check_local_environment(_environment(ADRIE_IMAGE=image), repository_root=REPOSITORY_ROOT)


@pytest.mark.parametrize(
    "data_root",
    [
        "",
        "stage1-data",
        "./stage1-data",
        "../thoth-stage1",
        "/home/operator/../thoth-stage1",
        "C:/Users/operator/checkouts/CLIPPER/stage1-data",
        "/mnt/c/Users/operator/checkouts/CLIPPER/stage1-data",
        "/mnt/c/users/operator/checkouts/clipper/browser-profile",
    ],
)
def test_relative_or_in_repository_data_root_is_rejected(data_root: str) -> None:
    with pytest.raises(LocalPreflightError):
        check_local_environment(
            _environment(ADRIE_LOCAL_DATA_ROOT=data_root), repository_root=REPOSITORY_ROOT
        )


@pytest.mark.parametrize(
    "secret",
    [
        "ADRIE_CONTROL_PLANE_API_KEY",
        "ADRIE_POSTGRES_PASSWORD",
        "ADRIE_EDITOR_POSTGRES_PASSWORD",
        "ADRIE_MEDIA_S3_ACCESS_KEY",
        "ADRIE_MEDIA_S3_SECRET_KEY",
    ],
)
@pytest.mark.parametrize("value", ["", "   ", "replace-with-local-secret"])
def test_missing_or_placeholder_secret_is_rejected(secret: str, value: str) -> None:
    with pytest.raises(LocalPreflightError):
        check_local_environment(_environment(**{secret: value}), repository_root=REPOSITORY_ROOT)


def test_failure_messages_never_echo_the_offending_value() -> None:
    values = _environment(
        ADRIE_IMAGE="ghcr.io/epitomiclabs/adrie:secret-looking-tag",
        ADRIE_CONTROL_PLANE_API_KEY="super-secret-api-key",
    )

    with pytest.raises(LocalPreflightError) as failure:
        check_local_environment(values, repository_root=REPOSITORY_ROOT)

    message = str(failure.value)
    assert "ADRIE_IMAGE" in message
    assert "secret-looking-tag" not in message
    assert "super-secret-api-key" not in message


def test_environment_file_loading_keeps_comments_and_quotes_out(tmp_path: Path) -> None:
    env_file = tmp_path / ".env.stage1.local"
    env_file.write_text(
        f"# comment\n\nADRIE_IMAGE='{VALID_IMAGE}'\n"
        'ADRIE_LOCAL_DATA_ROOT="/home/operator/thoth-stage1"\n',
        encoding="utf-8",
    )

    values = load_local_environment(env_file)

    assert values["ADRIE_IMAGE"] == VALID_IMAGE
    assert values["ADRIE_LOCAL_DATA_ROOT"] == "/home/operator/thoth-stage1"


def test_malformed_environment_file_is_rejected_without_echoing_content(tmp_path: Path) -> None:
    env_file = tmp_path / ".env.stage1.local"
    env_file.write_text("ADRIE_POSTGRES_PASSWORD\n", encoding="utf-8")

    with pytest.raises(LocalPreflightError) as failure:
        load_local_environment(env_file)

    assert "ADRIE_POSTGRES_PASSWORD" not in str(failure.value)


def test_missing_environment_file_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(LocalPreflightError):
        load_local_environment(tmp_path / "absent.env")


def _write_environment(directory: Path, **overrides: str) -> Path:
    env_file = directory / ".env.stage1.local"
    values = _environment(**overrides)
    lines = [f"{name}={value}" for name, value in values.items()]
    env_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return env_file


def test_preflight_command_accepts_an_approved_environment(tmp_path: Path) -> None:
    result = runner.invoke(
        app,
        ["operations", "local-preflight", "--env-file", str(_write_environment(tmp_path))],
    )

    assert result.exit_code == 0


def test_preflight_command_rejects_a_mutable_image_without_echoing_values(tmp_path: Path) -> None:
    env_file = _write_environment(
        tmp_path,
        ADRIE_IMAGE="ghcr.io/epitomiclabs/adrie:latest",
        ADRIE_CONTROL_PLANE_API_KEY="super-secret-api-key",
    )

    result = runner.invoke(app, ["operations", "local-preflight", "--env-file", str(env_file)])

    assert result.exit_code == 1
    assert "ADRIE_IMAGE" in result.output
    assert "latest" not in result.output
    assert "super-secret-api-key" not in result.output


def test_missing_preview_signing_key_is_rejected() -> None:
    environment = _environment()
    del environment["ADRIE_EDITOR_PREVIEW_SIGNING_KEY"]

    with pytest.raises(LocalPreflightError) as failure:
        check_local_environment(environment, repository_root=REPOSITORY_ROOT)

    assert "ADRIE_EDITOR_PREVIEW_SIGNING_KEY" in str(failure.value)


def test_placeholder_preview_signing_key_is_rejected_without_echoing_it() -> None:
    with pytest.raises(LocalPreflightError) as failure:
        check_local_environment(
            _environment(ADRIE_EDITOR_PREVIEW_SIGNING_KEY="replace-with-local-secret"),
            repository_root=REPOSITORY_ROOT,
        )

    assert "replace-with-local-secret" not in str(failure.value)


def test_default_env_file_prefers_env_local(tmp_path: Path) -> None:
    from adrie_control_plane.operations.local_preflight import default_local_env_file

    (tmp_path / ".env.local").write_text("", encoding="utf-8")
    (tmp_path / ".env.stage1.local").write_text("", encoding="utf-8")
    assert default_local_env_file(tmp_path) == tmp_path / ".env.local"


def test_default_env_file_falls_back_to_the_old_name(tmp_path: Path) -> None:
    from adrie_control_plane.operations.local_preflight import default_local_env_file

    (tmp_path / ".env.stage1.local").write_text("", encoding="utf-8")
    assert default_local_env_file(tmp_path) == tmp_path / ".env.stage1.local"


def test_default_env_file_names_env_local_when_neither_exists(tmp_path: Path) -> None:
    from adrie_control_plane.operations.local_preflight import default_local_env_file

    assert default_local_env_file(tmp_path) == tmp_path / ".env.local"


def _old_names(values: dict[str, str]) -> dict[str, str]:
    return {
        name.replace("ADRIE_LOCAL_", "THOTH_STAGE1_").replace("ADRIE_", "THOTH_"): value
        for name, value in values.items()
    }


def test_preflight_accepts_old_stage1_names() -> None:
    check_local_environment(_old_names(VALID_ENVIRONMENT), repository_root=REPOSITORY_ROOT)


def test_preflight_rejects_a_renamed_pair_that_differs() -> None:
    values = {**VALID_ENVIRONMENT, "THOTH_STAGE1_DATA_ROOT": "/home/operator/elsewhere"}
    with pytest.raises(LocalPreflightError) as caught:
        check_local_environment(values, repository_root=REPOSITORY_ROOT)
    message = str(caught.value)
    assert "ADRIE_LOCAL_DATA_ROOT" in message and "THOTH_STAGE1_DATA_ROOT" in message
    assert "elsewhere" not in message
