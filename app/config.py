# backend/app/config.py

from pydantic_settings import BaseSettings
from functools import lru_cache
from app.utils.keyvault import get_secret
import os


class Settings(BaseSettings):
    """Application settings (Pydantic-safe)."""

    # General
    azure_keyvault_url: str | None = None

    # Storage
    BLOB_CONN_STR: str | None = None
    POSTGRES_CONN_STR: str | None = None

    # Azure Search
    search_endpoint: str | None = None
    search_api_key: str | None = None
    search_index_name: str | None = None

    # OpenAI / Embeddings
    deployment: str | None = None
    endpoint: str | None = None
    api_key: str | None = None

    # Service Bus (optional)
    service_bus_connection_string: str | None = None

    # Redis
    azure_redis_host: str | None = None
    redis_password: str | None = None

    class Config:
        env_file = ".env"


@lru_cache
def get_settings() -> Settings:
    """
    Load settings from Key Vault with fallback to environment variables.
    """
    settings = Settings()

    def safe_get(secret_name: str, env_key: str):
        try:
            return get_secret(secret_name)
        except Exception:
            return os.getenv(env_key)

    # Storage
    settings.BLOB_CONN_STR = safe_get("BLOB-CONN-STR", "BLOB_CONN_STR")
    settings.POSTGRES_CONN_STR = safe_get("POSTGRES-CONN-STR", "POSTGRES_CONN_STR")

    # Azure Search
    settings.search_endpoint = safe_get("AZURE-SEARCH-ENDPOINT", "SEARCH_ENDPOINT")
    settings.search_api_key = safe_get("SEARCH-AI-KEY", "SEARCH_API_KEY")
    settings.search_index_name = safe_get("SEARCH-INDEX-NAME", "SEARCH_INDEX_NAME")

    # OpenAI
    settings.deployment = safe_get("AzureOpenAI-embedding-DeploymentName", "OPENAI_DEPLOYMENT")
    settings.endpoint = safe_get("AzureOpenAI-embedding-Endpoint", "OPENAI_ENDPOINT")
    settings.api_key = safe_get("AzureOpenAI-embedding-Key", "OPENAI_API_KEY")

    # Service Bus (optional)
    settings.service_bus_connection_string = safe_get("SERVICE-BUS-CONN-STR", "SERVICE_BUS_CONN_STR")

    # Redis
    settings.azure_redis_host = safe_get("REDIS-HOST", "REDIS_HOST")
    settings.redis_password = safe_get("REDIS-PASSWORD", "REDIS_PASSWORD")

    return settings