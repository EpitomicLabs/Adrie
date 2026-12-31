"""The person cut-outs' rollback script leaves rows an older image reads (spec 2026-12-31)."""

from __future__ import annotations

import json
from pathlib import Path

import psycopg

from tests.postgres_support import DATABASE_URL, empty_tables, needs_postgres, reset_schema

pytestmark = needs_postgres

SCRIPT = Path(__file__).resolve().parents[3] / "scripts" / "ops" / "person-cutouts-rollback.sql"


def test_the_rollback_removes_only_the_new_value_and_keeps_a_copy() -> None:
    reset_schema()
    empty_tables()
    drafts = {
        "new_a": (("style_a", 6), ("style_a", 5)),
        "old_a": (("style_a", 5), ("style_a", 5)),
        "own": (("style_c", 6), ("style_c", 6)),
    }
    plain = {"name": "S", "narration": {"starter": "x"}}
    people = {"name": "S", "narration": {"starter": "x", "show_people": True}}
    with psycopg.connect(DATABASE_URL, autocommit=True) as db:
        db.execute("INSERT INTO workspaces (workspace_id, name) VALUES ('w', 'W')")
        for name, ((style, revision), _) in drafts.items():
            stored = {"style": {"template_id": style, "revision": revision}, "clips": []}
            db.execute(
                "INSERT INTO edit_document_revisions (project_id, document_id, revision, "
                "document_json) VALUES ('p', %s, 1, %s)",
                (name, json.dumps(stored)),
            )
        for revision, body in ((1, plain), (2, people)):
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

        read = dict(
            db.execute("SELECT document_id, document_json FROM edit_document_revisions").fetchall()
        )
        assert {
            name: (row["style"]["template_id"], row["style"]["revision"]) for name, row in read.items()
        } == {
            name: after for name, (_, after) in drafts.items()
        }
        for table, column in (("style_templates", "body"), ("gallery_items", "payload")):
            rows = db.execute(f"SELECT {column}::jsonb FROM {table}").fetchall()
            assert [row[0] for row in rows] == [plain, plain]
            copies = db.execute(f"SELECT {column}::jsonb FROM {table}_people_backup").fetchall()
            assert [row[0] for row in copies] == [people]
