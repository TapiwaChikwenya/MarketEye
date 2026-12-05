"""UUID column that accepts strings on every dialect.

PostgreSQL stores a native UUID. SQLite, used by the offline test suite,
stores the hex form. Callers sometimes pass the id as a string (JWT ``sub``).
The SQLite UUID binder calls ``value.hex`` and crashes on that string.
"""

from __future__ import annotations

import uuid

from sqlalchemy import Uuid
from sqlalchemy.types import TypeDecorator


class GUID(TypeDecorator):
    impl = Uuid
    cache_ok = True

    def load_dialect_impl(self, dialect):
        return dialect.type_descriptor(Uuid(as_uuid=True))

    def process_bind_param(self, value, dialect):
        if value is None or isinstance(value, uuid.UUID):
            return value
        return uuid.UUID(str(value))

    def process_result_value(self, value, dialect):
        if value is None or isinstance(value, uuid.UUID):
            return value
        return uuid.UUID(str(value))
