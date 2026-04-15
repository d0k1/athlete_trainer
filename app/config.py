from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Garmin
    garmin_email: str = ""
    garmin_password: str = ""

    # FatSecret
    fatsecret_api_key: str = ""
    fatsecret_shared_secret: str = ""

    # LLM
    openai_api_key: str = ""
    anthropic_api_key: str = ""

    # Science
    semanticscholar_api_key: str = ""
    ncbi_email: str = ""

    # App
    database_url: str = "sqlite+aiosqlite:///db.sqlite3"
    chromadb_path: str = "./data/chromadb"
    debug: bool = False


settings = Settings()
