from typing import Optional
from asyncpg import Record
from asyncpg.pool import Pool
from asyncpg.connection import Connection

VALID_SORT_FIELDS = {"recall_date", "product_name"}
VALID_SORT_DIRECTIONS = {"asc", "desc"}


def wrap_with_single_quotes(value: str) -> str:
    return f"'{value}'"


async def get_recall_notices(
    db_connection_pool: Pool,
    product_categories: Optional[str] = None,
    recall_publisher: Optional[str] = None,
    sort_by: str = "recall_date",
    sort_direction: str = "desc",
    limit: int = 10,
    offset: int = 0,
) -> list[Record]:
    """
    Get recall notices with filtering, sorting, and pagination.

    Args:
        product_categories: Filter by product categories (comma-separated)
        recall_publisher: Filter by recall publisher
        sort_by: Field to sort by (recall_date, created_at, product_name)
        sort_direction: Sort order (asc, desc)
        limit: Number of records to return (default: 10)
        offset: Number of records to skip (default: 0)

    Returns:
        List of RecallNotice objects
    """
    # Build the base query
    query = "SELECT * FROM recall_notice"
    params = []

    # Add WHERE clauses for filtering
    where_conditions = []
    next_param_position = 0

    if product_categories and len(product_categories) > 0:
        quoted_categories = [
            wrap_with_single_quotes(category) for category in product_categories
        ]
        comma_separated_quoted_categories = ",".join(quoted_categories)
        where_conditions.append(
            f"product_categories ?| ARRAY[{comma_separated_quoted_categories}]"
        )

    if recall_publisher:
        next_param_position = 1 + next_param_position
        where_conditions.append(f"recall_publisher LIKE ${next_param_position}")
        params.append(recall_publisher)

    if where_conditions:
        query += f" WHERE {' AND '.join(where_conditions)}"

    # Add ORDER BY clause
    if sort_by not in VALID_SORT_FIELDS:
        sort_by = "recall_date"

    if sort_direction not in VALID_SORT_DIRECTIONS:
        sort_direction = "desc"

    query += f" ORDER BY {sort_by} {sort_direction.upper()}"

    # Add LIMIT and OFFSET
    next_param_position = 1 + next_param_position
    query += f" LIMIT ${next_param_position}"
    params.append(limit)

    if offset > 0:
        next_param_position = 1 + next_param_position
        query += f" OFFSET ${next_param_position}"
        params.append(offset)

    # Execute the query
    connection: Connection
    async with db_connection_pool.acquire() as connection:
        rows: list[Record] = await connection.fetch(query, *params)

    return rows
