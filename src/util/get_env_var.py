import os
from dotenv import load_dotenv

load_dotenv()

ALLOWED_ENV_VARS = {
    "GOOGLE_API_KEY": True,

    "DEFAULT_PG_DATABASE": True,
    "RECALL_DATA_PG_DATABASE": True,
    "PG_HOST": True,
    "PG_PORT": True,
    "PG_USERNAME": True,
    "PG_PASSWORD": True,
    
    "MILVUS_HOST": True,
    "MILVUS_PORT": True,
    
    "OTEL_SERVICE_NAME": True,
    "OTEL_EXPORTER_OTLP_ENDPOINT": True,
    "OTEL_RESOURCE_ATTRIBUTES": True,
}


def get_env_var(key: str) -> str:
    if ALLOWED_ENV_VARS[key] is not True:
        raise ValueError(f"Invalid environment variable: {key}")

    return os.getenv(key)
