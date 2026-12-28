"""Apply the shipped 0042_footage_threads.sql verbatim."""

from adrie_control_plane.operations.editor_migrations import execute_sql_file

revision = "0042"
down_revision = "0041"


def upgrade() -> None:
    execute_sql_file(__file__)
