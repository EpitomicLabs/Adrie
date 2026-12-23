"""Apply the shipped 0041_source_proxy_per_platform.sql verbatim."""

from adrie_control_plane.operations.editor_migrations import execute_sql_file

revision = "0041"
down_revision = "0040"


def upgrade() -> None:
    execute_sql_file(__file__)
