"""Portable SQLAlchemy column types for PostgreSQL production and SQLite tests."""

from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import JSON, String
from sqlalchemy.dialects import postgresql
from sqlalchemy.engine import Dialect
from sqlalchemy.types import TypeDecorator

# Native JSONB on PostgreSQL, standard JSON on SQLite/other dialects.
JSONType = JSON().with_variant(postgresql.JSONB(astext_type=String()), "postgresql")


class StringListType(TypeDecorator[list[str]]):
    """Stores a list of strings as TEXT[] on PostgreSQL and JSON on SQLite."""

    impl = JSON
    cache_ok = True

    def load_dialect_impl(self, dialect: Dialect) -> Any:
        if dialect.name == "postgresql":
            return dialect.type_descriptor(postgresql.ARRAY(String()))
        return dialect.type_descriptor(JSON())

    def process_bind_param(self, value: list[str] | None, dialect: Dialect) -> list[str]:
        if value is None:
            return []
        return list(value)

    def process_result_value(self, value: Any, dialect: Dialect) -> list[str]:
        if value is None:
            return []
        return [str(item) for item in value]


class Vector384Type(TypeDecorator[list[float] | None]):
    """Stores 384-dim embeddings as pgvector VECTOR(384) on PostgreSQL and JSON on SQLite."""

    impl = JSON
    cache_ok = True

    def load_dialect_impl(self, dialect: Dialect) -> Any:
        if dialect.name == "postgresql":
            return dialect.type_descriptor(Vector(384))
        return dialect.type_descriptor(JSON())

    def process_bind_param(
        self, value: list[float] | None, dialect: Dialect
    ) -> list[float] | None:
        if value is None:
            return None
        return [float(x) for x in value]

    def process_result_value(self, value: Any, dialect: Dialect) -> list[float] | None:
        if value is None:
            return None
        return [float(x) for x in value]
