"""
Paramètres centralisés — chargés depuis .env via pydantic-settings.
Usage : from config.settings import settings
"""

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

# Chemin absolu vers .env — fonctionne quel que soit le répertoire de lancement
_ENV_FILE = Path(__file__).parent.parent / ".env"


class Settings(BaseSettings):
    # PostgreSQL
    postgres_host: str = Field("localhost", env="POSTGRES_HOST")
    postgres_port: int = Field(5433, env="POSTGRES_PORT")
    postgres_db: str = Field("olist_db", env="POSTGRES_DB")
    postgres_user: str = Field("olist_user", env="POSTGRES_USER")
    postgres_password: str = Field("olist_pass", env="POSTGRES_PASSWORD")

    # Neo4j
    neo4j_uri: str = Field("bolt://localhost:7687", env="NEO4J_URI")
    neo4j_user: str = Field("neo4j", env="NEO4J_USER")
    neo4j_password: str = Field("neo4j_pass", env="NEO4J_PASSWORD")

    # Qdrant
    qdrant_host: str = Field("localhost", env="QDRANT_HOST")
    qdrant_port: int = Field(6333, env="QDRANT_PORT")

    # LLM (Azure AI Foundry)
    azure_openai_api_key: str = Field("", env="AZURE_OPENAI_API_KEY")
    azure_openai_endpoint: str = Field("", env="AZURE_OPENAI_ENDPOINT")
    azure_openai_deployment: str = Field("grok-4-1-fast-reasoning", env="AZURE_OPENAI_DEPLOYMENT")

    # App
    app_env: str = Field("development", env="APP_ENV")
    log_level: str = Field("INFO", env="LOG_LEVEL")

    @property
    def postgres_url(self) -> str:
        return (
            f"postgresql://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    model_config = SettingsConfigDict(
        env_file=str(_ENV_FILE),
        env_file_encoding="utf-8",
        case_sensitive=False,
    )


settings = Settings()
