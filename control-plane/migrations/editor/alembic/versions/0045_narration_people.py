"""Apply the shipped 0045_narration_people.sql verbatim."""

from adrie_control_plane.operations.editor_migrations import execute_sql_file

revision = "0045"
down_revision = "0044"


def upgrade() -> None:
    execute_sql_file(__file__)
