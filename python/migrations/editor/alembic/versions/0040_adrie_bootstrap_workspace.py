"""Apply the shipped 0040_adrie_bootstrap_workspace.sql verbatim."""

from thoth_control_plane.operations.editor_migrations import execute_sql_file

revision = "0040"
down_revision = "0039"


def upgrade() -> None:
    execute_sql_file(__file__)
