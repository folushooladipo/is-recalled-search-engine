import os
from dotenv import load_dotenv

load_dotenv()

ALLOWED_ENV_VARS = {
    "GOOGLE_API_KEY": True,
    "RECALL_DATA_KEYSPACE": True,
}


def get_env_var(key: str) -> str:
    if ALLOWED_ENV_VARS[key] is not True:
        raise ValueError(f"Invalid environment variable: {key}")

    return os.getenv(key)
