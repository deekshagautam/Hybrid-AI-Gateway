import pytest

from pydantic import ValidationError

from config.settings import (
    Settings,
    safe_settings_summary,
)


def test_invalid_local_timeout_is_rejected():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            local_timeout_seconds=0,
        )


def test_invalid_cloud_timeout_is_rejected():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            cloud_timeout_seconds=0,
        )


def test_invalid_cloud_retries_are_rejected():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            cloud_max_retries=10,
        )


def test_invalid_prompt_limit_is_rejected():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            max_prompt_chars=0,
        )


def test_invalid_request_body_limit_is_rejected():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            max_request_body_bytes=100,
        )


def test_default_models_are_correct():
    settings = Settings(
        _env_file=None,
    )

    assert settings.local_model_name == "gemma3:4b"

    assert (
        settings.cloud_model_name
        == "openai/gpt-oss-120b"
    )


def test_safe_summary_never_exposes_secrets():
    settings = Settings(
        _env_file=None,
        groq_api_key="super-secret-groq-key",
        gateway_api_key="super-secret-gateway-key",
    )

    summary = safe_settings_summary(
        settings
    )

    serialized = str(
        summary
    )

    assert (
        summary["groq_api_key_configured"]
        is True
    )

    assert (
        summary["gateway_api_key_configured"]
        is True
    )

    assert (
        "super-secret-groq-key"
        not in serialized
    )

    assert (
        "super-secret-gateway-key"
        not in serialized
    )