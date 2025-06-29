from cassandra.cluster import Cluster

from src.util.get_env_var import get_env_var


cassandra_cluster = Cluster(["127.0.0.1"], port=9042)


def get_cluster() -> Cluster:
    return cassandra_cluster


async def setup_db():
    cluster = get_cluster()
    db_session = cluster.connect()

    keyspace = get_env_var("RECALL_DATA_KEYSPACE")

    db_session.execute(f"""
CREATE KEYSPACE IF NOT EXISTS {keyspace} WITH REPLICATION = {{
  'class': 'SimpleStrategy',
  'replication_factor': 1
}};""")

    db_session.execute(f"""
CREATE TABLE IF NOT EXISTS {keyspace}.recall_notice (
    id uuid PRIMARY KEY,
    product_name text,
    product_manufacturer text,
    product_categories text,
    recall_date date,
    recall_publisher text,
    recall_summary text,
    recall_description text,
    original_recall_url text,
    original_recall_as_markdown text,
    created_at timestamp
);""")


# NOTE: it is assumed that this runs after `setup_db()` ran on-server-startup.
def get_session_for_recall_data_keyspace():
    cluster = get_cluster()
    keyspace = get_env_var("RECALL_DATA_KEYSPACE")
    return cluster.connect(keyspace=keyspace)
