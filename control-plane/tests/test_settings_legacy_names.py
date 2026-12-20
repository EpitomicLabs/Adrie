"""Old THOTH_ setting names keep working while the env files still use them (rename PR 2a)."""

import logging

import pytest
from pydantic_settings import BaseSettings, SettingsConfigDict

from adrie_control_plane import config
from adrie_control_plane.config import LegacyEnvSource, SettingsValidationError, read_env


class Sample(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="", case_sensitive=True)

    ADRIE_PORT: int = 1
    ADRIE_CATALOG: list[str] = []
    ADRIE_LOCAL_DATA_ROOT: str | None = None

    @classmethod
    def settings_customise_sources(cls, settings_cls, init_settings, **_sources):
        return (init_settings, LegacyEnvSource(settings_cls))


@pytest.fixture(autouse=True)
def _fresh_warnings(monkeypatch):
    monkeypatch.setattr(config, "_WARNED_LEGACY_NAMES", set())
    for name in ("ADRIE_PORT", "THOTH_PORT", "ADRIE_CATALOG", "THOTH_CATALOG"):
        monkeypatch.delenv(name, raising=False)


def test_old_name_fills_the_new_field(monkeypatch):
    monkeypatch.setenv("THOTH_PORT", "7")
    assert Sample().ADRIE_PORT == 7


def test_old_json_value_parses_like_the_new_one(monkeypatch):
    monkeypatch.setenv("THOTH_CATALOG", '["a"]')
    assert Sample().ADRIE_CATALOG == ["a"]


def test_stage1_name_fills_the_local_field(monkeypatch):
    monkeypatch.setenv("THOTH_STAGE1_DATA_ROOT", "/d")
    assert Sample().ADRIE_LOCAL_DATA_ROOT == "/d"


def test_new_name_wins_when_both_match(monkeypatch):
    monkeypatch.setenv("ADRIE_PORT", "7")
    monkeypatch.setenv("THOTH_PORT", "7")
    assert Sample().ADRIE_PORT == 7


def test_empty_new_name_uses_the_old_value(monkeypatch):
    monkeypatch.setenv("ADRIE_PORT", "")
    monkeypatch.setenv("THOTH_PORT", "7")
    assert Sample().ADRIE_PORT == 7


def test_conflict_names_both_and_hides_values(monkeypatch):
    monkeypatch.setenv("ADRIE_PORT", "7")
    monkeypatch.setenv("THOTH_PORT", "8")
    with pytest.raises(SettingsValidationError) as caught:
        Sample()
    message = str(caught.value)
    assert "ADRIE_PORT" in message and "THOTH_PORT" in message
    assert "7" not in message and "8" not in message


def test_warning_lists_old_names_once(monkeypatch, caplog):
    monkeypatch.setenv("THOTH_PORT", "7")
    with caplog.at_level(logging.WARNING):
        Sample()
        Sample()
    warnings = [r for r in caplog.records if "THOTH_PORT" in r.getMessage()]
    assert len(warnings) == 1
    assert warnings[0].levelno == logging.WARNING


def test_read_env_rules():
    assert read_env("ADRIE_X", {"ADRIE_X": "n", "THOTH_X": "n"}) == "n"
    assert read_env("ADRIE_X", {"THOTH_X": "o"}) == "o"
    assert read_env("ADRIE_X", {"ADRIE_X": "", "THOTH_X": "o"}) == "o"
    assert read_env("ADRIE_LOCAL_DATA_ROOT", {"THOTH_STAGE1_DATA_ROOT": "/d"}) == "/d"
    assert read_env("ADRIE_X", {}) is None
    assert read_env("OTHER", {"OTHER": "v"}) == "v"
    with pytest.raises(SettingsValidationError):
        read_env("ADRIE_X", {"ADRIE_X": "n", "THOTH_X": "o"})
