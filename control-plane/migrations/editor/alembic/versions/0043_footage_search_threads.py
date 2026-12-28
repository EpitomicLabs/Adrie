"""Apply the shipped 0043_footage_search_threads.sql verbatim."""

from adrie_control_plane.operations.editor_migrations import execute_sql_file

revision = "0043"
down_revision = "0042"


def upgrade() -> None:
    execute_sql_file(__file__)
