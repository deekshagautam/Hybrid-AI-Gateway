from fastapi.testclient import TestClient

import api.routes
import security.auth

from main import app


TEST_API_KEY = "test-gateway-api-key"


client = TestClient(
    app,
    raise_server_exceptions=False,
)


def auth_headers():
    return {
        "X-API-Key": TEST_API_KEY
    }


def test_oversized_request_is_rejected(
    monkeypatch,
):
    monkeypatch.setattr(
        security.auth,
        "GATEWAY_API_KEY",
        TEST_API_KEY,
    )

    huge_prompt = "A" * 70_000

    response = client.post(
        "/v1/chat",
        headers=auth_headers(),
        json={
            "prompt": huge_prompt
        },
    )

    assert response.status_code == 413

    assert response.json() == {
        "detail": "Request body is too large."
    }


def test_prompt_over_schema_limit_is_rejected_safely(
    monkeypatch,
):
    monkeypatch.setattr(
        security.auth,
        "GATEWAY_API_KEY",
        TEST_API_KEY,
    )

    # Larger than the 20,000-character Pydantic
    # prompt limit, but smaller than the 64 KB
    # HTTP-body limit.
    private_text = (
        "VERY_PRIVATE_TEXT_"
        + ("A" * 21_000)
    )

    response = client.post(
        "/v1/chat",
        headers=auth_headers(),
        json={
            "prompt": private_text
        },
    )

    assert response.status_code == 422

    response_text = response.text

    # Raw submitted data must not be echoed.
    assert (
        "VERY_PRIVATE_TEXT_"
        not in response_text
    )

    assert (
        response.json()["detail"]
        == "Request validation failed."
    )


def test_internal_exception_is_sanitized(
    monkeypatch,
):
    monkeypatch.setattr(
        security.auth,
        "GATEWAY_API_KEY",
        TEST_API_KEY,
    )

    def broken_gateway(prompt: str):
        raise RuntimeError(
            "SECRET_INTERNAL_DATABASE_PASSWORD"
        )

    monkeypatch.setattr(
        api.routes,
        "process_request",
        broken_gateway,
    )

    response = client.post(
        "/v1/chat",
        headers=auth_headers(),
        json={
            "prompt": "Explain APIs."
        },
    )

    assert response.status_code == 500

    assert response.json() == {
        "detail": (
            "An internal gateway error occurred."
        )
    }

    assert (
        "SECRET_INTERNAL_DATABASE_PASSWORD"
        not in response.text
    )