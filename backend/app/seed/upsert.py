"""Small helper for idempotent seeding.

Every seed insert is an INSERT ... ON CONFLICT (natural key) DO UPDATE, so
running the seed twice never duplicates a row.
"""

from typing import Any

from sqlalchemy import Table
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session


def upsert(
    session: Session,
    model: Any,
    rows: list[dict[str, Any]],
    index_elements: list[str],
    update: bool = True,
) -> None:
    """Insert `rows` into `model`'s table, keyed by `index_elements`."""
    if not rows:
        return
    table: Table = model.__table__
    statement = pg_insert(table).values(rows)
    if update:
        update_columns = {
            column.name: statement.excluded[column.name]
            for column in table.columns
            if column.name not in index_elements and not column.primary_key
        }
        statement = statement.on_conflict_do_update(
            index_elements=index_elements, set_=update_columns
        )
    else:
        statement = statement.on_conflict_do_nothing(index_elements=index_elements)
    session.execute(statement)
