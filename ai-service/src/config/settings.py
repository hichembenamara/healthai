from functools import lru_cache

from pydantic import AliasChoices, Field, model_validator
from pydantic_settings import BaseSettings

INSECURE_SECRET_DEFAULTS = {"", "change-me-in-production", "change-me-local-dev", "secret"}
MIN_SECRET_LENGTH = 32


class Settings(BaseSettings):
    # App
    APP_ENV: str = "development"
    # Accepte SECRET_KEY ou AI_SECRET_KEY (nom documenté dans .env racine / docker-compose).
    SECRET_KEY: str = Field(
        default="",
        validation_alias=AliasChoices("SECRET_KEY", "AI_SECRET_KEY"),
    )

    # CORS
    ALLOWED_ORIGINS: list[str] = ["http://localhost:3000", "http://localhost:5173"]
    ALLOWED_HOSTS: list[str] = ["*"]

    # HuggingFace
    HF_API_KEY: str = ""
    HF_FOOD_MODEL: str = "google/vit-base-patch16-224"
    HF_INFERENCE_URL: str = "https://api-inference.huggingface.co/models"

    # Google Vision (optionnel)
    GOOGLE_VISION_API_KEY: str = ""

    # Google Gemini Vision
    GEMINI_API_KEY: str = ""

    # Ollama (LLM local)
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.2"

    # USDA FoodData Central
    USDA_API_KEY: str = ""
    USDA_BASE_URL: str = "https://api.nal.usda.gov/fdc/v1"

    # MariaDB (BDD existante HealthAI)
    MARIADB_HOST: str = "localhost"
    MARIADB_PORT: int = 3306
    MARIADB_USER: str = "root"
    MARIADB_PASSWORD: str = ""
    MARIADB_DB: str = "healthai_coaching"

    # MongoDB
    MONGODB_URL: str = "mongodb://localhost:27017"
    MONGODB_DB: str = "healthai_coach"

    # Backend HealthAI (optionnel — branché plus tard)
    BACKEND_API_URL: str = ""
    BACKEND_API_KEY: str = ""

    # Rate limiting
    RATE_LIMIT_PER_MINUTE: int = 30

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}

    @model_validator(mode="after")
    def _enforce_production_secret(self) -> "Settings":
        # Fail-fast : refuse de démarrer en production avec un secret par défaut/faible.
        if self.APP_ENV.strip().lower() == "production":
            if (
                self.SECRET_KEY in INSECURE_SECRET_DEFAULTS
                or self.SECRET_KEY.startswith("exemple-factice-")
                or len(self.SECRET_KEY) < MIN_SECRET_LENGTH
            ):
                raise ValueError(
                    "SECRET_KEY (AI_SECRET_KEY) non sécurisé en production : "
                    f"définissez une valeur forte (>= {MIN_SECRET_LENGTH} caractères)."
                )
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
