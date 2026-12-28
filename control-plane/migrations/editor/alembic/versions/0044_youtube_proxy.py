"""Apply the shipped 0044_youtube_proxy.sql verbatim."""

from adrie_control_plane.operations.editor_migrations import execute_sql_file

revision = "0044"
down_revision = "0043"


def upgrade() -> None:
    execute_sql_file(__file__)
