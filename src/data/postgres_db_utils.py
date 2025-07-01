from asyncpg import connect as asyncpg_connect
from asyncpg.connection import Connection
from asyncpg.pool import Pool, create_pool as asyncpg_create_pool
from src.util.get_env_var import get_env_var


RECALL_DATA_PG_DATABASE = get_env_var("RECALL_DATA_PG_DATABASE")
DEFAULT_PG_DATABASE = get_env_var("DEFAULT_PG_DATABASE")

PG_HOST = get_env_var("PG_HOST")
PG_PORT = get_env_var("PG_PORT")
PG_USERNAME = get_env_var("PG_USERNAME")
PG_PASSWORD = get_env_var("PG_PASSWORD")

DB_POOL_APP_KEY = "pg_pool_for_recall_data_db"


async def setup_pg_db() -> Pool:
    # First, connect to some default database in the server and create our database.
    db_connection: Connection = await asyncpg_connect(
        database=DEFAULT_PG_DATABASE,
        host=PG_HOST,
        port=PG_PORT,
        user=PG_USERNAME,
        password=PG_PASSWORD,
    )

    db_names = await db_connection.fetch(
        # Inspired by: https://www.postgresqltutorial.com/postgresql-administration/postgresql-show-databases/
f"""
SELECT datname from pg_database
WHERE datname LIKE '{RECALL_DATA_PG_DATABASE}';
"""
    )
    if len(db_names) == 0:
        await db_connection.execute(f"CREATE DATABASE {RECALL_DATA_PG_DATABASE};")
        print(f'##### Created "{RECALL_DATA_PG_DATABASE}" database for storing recall data. #####')

    await db_connection.close()

    # Got this idea of creatting a pool and adding it to `app` from these docs:
    # https://magicstack.github.io/asyncpg/current/usage.html#connection-pools
    db_connection_pool = await asyncpg_create_pool(
        database=RECALL_DATA_PG_DATABASE,
        host=PG_HOST,
        port=PG_PORT,
        user=PG_USERNAME,
        password=PG_PASSWORD,
    )

    async with db_connection_pool.acquire() as connection:
        await connection.execute(
"""
CREATE TABLE IF NOT EXISTS recall_notice (
    id SERIAL NOT NULL,

    product_name VARCHAR(255) NOT NULL,
    product_manufacturer VARCHAR(255) NOT NULL,
    product_categories JSONB NOT NULL,

    recall_date DATE NOT NULL,
    recall_publisher VARCHAR(255) NOT NULL,
    recall_summary TEXT NOT NULL,
    recall_description TEXT NOT NULL,

    original_recall_url VARCHAR(255) NOT NULL,
    original_recall_as_markdown TEXT NOT NULL,

    created_at TIMESTAMP NOT NULL DEFAULT NOW(),

    PRIMARY KEY (id)
);"""
        )

    return db_connection_pool
