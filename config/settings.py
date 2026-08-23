from functools import lru_cache

from pydantic import (
    Field,
    SecretStr,
)

from pydantic_settings import (
    BaseSettings,
    SettingsConfigDict,
)


class Settings(BaseSettings):
    """
    Central runtime configuration for the
    Hybrid AI Gateway.

    Values are loaded from environment variables
    or from the local .env file.

    Pydantic validates all settings when they
    are loaded.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # -----------------------------------------------------
    # Secrets
    # -----------------------------------------------------

    groq_api_key: SecretStr | None = None

    gateway_api_key: SecretStr | None = None

    # -----------------------------------------------------
    # Model configuration
    # -----------------------------------------------------

    local_model_name: str = Field(
        default="gemma3:4b",
        min_length=1,
    )

    cloud_model_name: str = Field(
        default="openai/gpt-oss-120b",
        min_length=1,
    )

    # -----------------------------------------------------
    # Ollama configuration
    #
    # Local development:
    # http://localhost:11434
    #
    # Docker on Mac:
    # http://host.docker.internal:11434
    # -----------------------------------------------------

    ollama_host: str = Field(
        default="http://localhost:11434",
        min_length=1,
    )

    # -----------------------------------------------------
    # Provider resilience
    # -----------------------------------------------------

    local_timeout_seconds: float = Field(
        default=30.0,
        gt=0,
        le=300,
    )

    cloud_timeout_seconds: float = Field(
        default=15.0,
        gt=0,
        le=120,
    )

    cloud_max_retries: int = Field(
        default=1,
        ge=0,
        le=5,
    )

    # -----------------------------------------------------
    # API limits
    # -----------------------------------------------------

    max_request_body_bytes: int = Field(
        default=65_536,
        ge=1_024,
        le=1_048_576,
    )

    max_prompt_chars: int = Field(
        default=20_000,
        ge=1,
        le=100_000,
    )


@lru_cache
def get_settings() -> Settings:
    """
    Load and validate application settings once
    per process.

    The result is cached so the .env file is not
    reread for every request.
    """

    return Settings()


def safe_settings_summary(
    settings: Settings | None = None,
) -> dict:
    """
    Return configuration information that is safe
    to print or inspect.

    Secret values are never returned.
    """

    settings = (
        settings
        or get_settings()
    )

    return {
        "groq_api_key_configured": (
            settings.groq_api_key
            is not None
        ),

        "gateway_api_key_configured": (
            settings.gateway_api_key
            is not None
        ),

        "local_model_name": (
            settings.local_model_name
        ),

        "cloud_model_name": (
            settings.cloud_model_name
        ),

        "ollama_host": (
            settings.ollama_host
        ),

        "local_timeout_seconds": (
            settings.local_timeout_seconds
        ),

        "cloud_timeout_seconds": (
            settings.cloud_timeout_seconds
        ),

        "cloud_max_retries": (
            settings.cloud_max_retries
        ),

        "max_request_body_bytes": (
            settings.max_request_body_bytes
        ),

        "max_prompt_chars": (
            settings.max_prompt_chars
        ),
    }


if __name__ == "__main__":

    settings = get_settings()

    print(
        "\nHYBRID AI GATEWAY SETTINGS"
    )

    print(
        "=" * 60
    )

    for key, value in (
        safe_settings_summary(
            settings
        ).items()
    ):

        print(
            f"{key}: {value}"
        )