from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    ollama_base_url: str = "http://localhost:11434"
    ollama_chat_model: str = "llama3.2"
    ollama_embed_model: str = "nomic-embed-text"

    neo4j_uri: str = ""
    neo4j_user: str = "neo4j"
    neo4j_password: str = "password"

    app_host: str = "0.0.0.0"
    app_port: int = 8000
    cors_origins: str = "*"

    chunk_size: int = 800
    chunk_overlap: int = 120
    max_upload_mb: int = 20
    data_dir: str = "./storage"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def storage_path(self) -> Path:
        p = Path(self.data_dir)
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def use_neo4j(self) -> bool:
        return bool(self.neo4j_uri.strip())


@lru_cache
def get_settings() -> Settings:
    return Settings()
