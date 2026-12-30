"""The spoken title's rollback script leaves rows an older image reads (spec 2026-12-29)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import psycopg
import pytest

from tests.postgres_support import DATABASE_URL, empty_tables, needs_postgres, reset_schema

pytestmark = needs_postgres

SCRIPT = Path(__file__).resolve().parents[3] / "scripts" / "ops" / "spoken-title-rollback.sql"
QUOTED = 'Kata "accent": true, di teks'
OLD_SCRIPT = {"beats": [{"beat": "main", "text": "Halo. Dunia."}], "headline": "Halo"}
DISPUTED = OLD_SCRIPT | {"disputed": ["ZZ5570 / ZZ55470"]}
NEW_SCRIPT = DISPUTED | {
    "opening": "Halo",
    "accent": "Halo",
    "opening_choices": [{"text": "Halo"}],
    "accusation": True,
}


def _document(style: str, revision: int, **word: Any) -> dict[str, Any]:
    words = [{"text": QUOTED, "from_frame": 0, "duration_in_frames": 3, **word}]
    return {
        "style": {"template_id": style, "revision": revision},
        "clips": [{"kind": "caption", "accent_slot": None, "cues": [{"words": words}]}],
    }


def test_the_rollback_removes_only_the_new_keys_and_keeps_a_copy() -> None:
    reset_schema()
    empty_tables()
    documents = {
        "new_a": (_document("style_a", 4, accent=True), _document("style_a", 3)),
        "new_b": (_document("style_b", 3, accent=True), _document("style_b", 2)),
        "custom": (_document("style_c", 4, accent=True), _document("style_c", 4)),
        "old": (_document("style_b", 2), _document("style_b", 2)),
    }
    style = {"name": "S", "narration": {"starter": "x"}}
    titled = {"name": "S", "narration": {"starter": "x", "spoken_title": True}}
    with psycopg.connect(DATABASE_URL, autocommit=True) as db:
        db.execute("INSERT INTO workspaces (workspace_id, name) VALUES ('w', 'W')")
        for name, (stored, _) in documents.items():
            db.execute(
                "INSERT INTO edit_document_revisions (project_id, document_id, revision, "
                "document_json) VALUES ('p', %s, 1, %s)",
                (name, json.dumps(stored)),
            )
        for name, script, previous in [
            ("new", NEW_SCRIPT, {"status": "done", "script": NEW_SCRIPT}),
            ("undo", OLD_SCRIPT, {"status": "done", "script": DISPUTED}),
            ("number", DISPUTED, None),
            ("old", OLD_SCRIPT, None),
            ("empty", None, {"status": "done", "script": None}),
        ]:
            db.execute(
                "INSERT INTO narrations (document_id, project_id, workflow_id, status, preset, "
                "script, previous) VALUES (%s, 'p', 'w', 'completed', '{}', %s, %s)",
                (name, script and json.dumps(script), previous and json.dumps(previous)),
            )
        for revision, body in ((1, style), (2, titled)):
            db.execute(
                "INSERT INTO style_templates (workspace_id, template_id, revision, body) "
                "VALUES ('w', 't', %s, %s)",
                (revision, json.dumps(body)),
            )
            db.execute(
                "INSERT INTO gallery_items (gallery_id, version, kind, slug, name, description, "
                "source_workspace_id, source_item_id, creator_credit, payload, published_at) "
                "VALUES ('g', %s, 'style_template', 's', 'n', '', 'w', 't', 'c', %s, now())",
                (revision, json.dumps(body)),
            )

        db.execute(SCRIPT.read_text(encoding="utf-8"))

        rows = db.execute("SELECT document_id, document_json FROM edit_document_revisions")
        assert dict(rows.fetchall()) == {name: after for name, (_, after) in documents.items()}
        rows = db.execute("SELECT document_id, script, previous FROM narrations")
        assert {name: (script, previous) for name, script, previous in rows.fetchall()} == {
            "new": (OLD_SCRIPT, {"status": "done", "script": OLD_SCRIPT}),
            "undo": (OLD_SCRIPT, {"status": "done", "script": OLD_SCRIPT}),
            "number": (OLD_SCRIPT, None),
            "old": (OLD_SCRIPT, None),
            "empty": (None, {"status": "done", "script": None}),
        }
        for table, column in (("style_templates", "body"), ("gallery_items", "payload")):
            rows = db.execute(f"SELECT {column} FROM {table}")
            assert [row[0] for row in rows.fetchall()] == [style, style]

        backups = {
            "edit_document_revisions": 3,
            "narrations": 3,
            "style_templates": 1,
            "gallery_items": 1,
        }
        for table, count in backups.items():
            rows = db.execute(f"SELECT count(*) FROM {table}_title_backup")
            assert rows.fetchone() == (count,)
        kept = db.execute(
            "SELECT document_json FROM edit_document_revisions_title_backup "
            "WHERE document_id = 'new_a'"
        )
        assert kept.fetchone() == (documents["new_a"][0],)

        with pytest.raises(psycopg.errors.DuplicateTable):
            db.execute(SCRIPT.read_text(encoding="utf-8"))
        db.rollback()
    reset_schema()  # the backup tables must not outlive this test
