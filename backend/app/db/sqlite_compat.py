"""Render PostgreSQL column types when the test suite uses SQLite.

Production stays on PostgreSQL. These compilers apply only to the sqlite
dialect, so Alembic migrations and the Postgres server are unchanged.
Without them, ``create_all`` raises ``Compiler ... can't render element of
type UUID`` (and the same for JSONB) and the admin tests never reach the
routes they are meant to cover.
"""

from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.ext.compiler import compiles


@compiles(UUID, "sqlite")
def _compile_uuid_sqlite(type_, compiler, **kw):  # noqa: ARG001
    return "CHAR(36)"


@compiles(JSONB, "sqlite")
def _compile_jsonb_sqlite(type_, compiler, **kw):  # noqa: ARG001
    return "JSON"
