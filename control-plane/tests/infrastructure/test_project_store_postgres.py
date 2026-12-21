"""The project store against a real PostgreSQL (DAST, 2026-12-21)."""

from __future__ import annotations

import os
from pathlib import Path

import psycopg
import pytest

from adrie_control_plane.infrastructure.project_store import ProjectStore
from adrie_control_plane.operations.editor_migrations import apply_editor_migrations

MIGRATIONS = Path(__file__).resolve().parents[2] / "migrations" / "editor"
DATABASE_URL = os.environ.get("ADRIE_TEST_EDITOR_DATABASE_URL", "")

pytestmark = pytest.mark.skipif(
    not DATABASE_URL, reason="ADRIE_TEST_EDITOR_DATABASE_URL points at a disposable Postgres"
)


@pytest.fixture
def store() -> ProjectStore:
    with psycopg.connect(DATABASE_URL, autocommit=True) as connection:
        connection.execute("DROP SCHEMA public CASCADE")
        connection.execute("CREATE SCHEMA public")
    apply_editor_migrations(DATABASE_URL, MIGRATIONS)
    return ProjectStore.connect(DATABASE_URL)


def test_postgres_refuses_a_nul_in_a_project_name(store: ProjectStore) -> None:
    # Why the API must refuse it first: the store can only report a database failure (503).
    with pytest.raises(Exception, match="project_store_unavailable"):
        store.create("a\x00b", "ws_bootstrap")
    assert store.create("plain", "ws_bootstrap").name == "plain"
