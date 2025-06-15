from google import genai
from src.util.get_env_vars import get_env_var

client = genai.Client(api_key=get_env_var("GOOGLE_API_KEY"))


def get_google_ai_client():
    return client
