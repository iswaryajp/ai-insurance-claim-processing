from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    llm_base_url: str
    llm_api_key: str
    vision_model: str
    text_model: str

    dataset_dir: str = "dataset"
    storage_dir: str = "storage"


@lru_cache
def get_settings() -> Settings:
    return Settings()