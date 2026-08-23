from fastapi.testclient import TestClient
import pytest

import api.routes
import security.auth

from main import app


client = TestClient(app)

TEST_API_KEY = "test-gateway-api-key"


@pytest.fixture(autouse=True)
def configure_test_api_key(monkeypatch):
    """
    Use a fake API key during tests.

    The real GATEWAY_API_KEY is never needed.
    """

    monkeypatch.setattr(
        security.auth,
        "GATEWAY_API_KEY",
        TEST_API_KEY,
    )


def auth_headers():
    return {
        "X-API-Key": TEST_API_KEY
    }


def fake_local_result(prompt: str) -> dict:
    return {
        "success": True,
        "initial_route": "LOCAL",
        "final_route": "LOCAL",
        "fallback_used": False,

        "routing": {
            "privacy": {
                "privacy_level": "PUBLIC",
                "cloud_allowed": True,
            },

            "task": {
                "task_type": "GENERAL",
            },

            "complexity": {
                "complexity_score": 1,
                "complexity_level": "LOW",
            },

            "reasons": [
                "Local model preferred."
            ],
        },

        "model_result": {
            "model": "gemma3:4b",
            "execution": "LOCAL",
            "response": (
                "An API allows software systems "
                "to communicate."
            ),
            "total_time_seconds": 0.5,
        },

        "validation": {
            "valid": True,
        },

        "error": None,
    }


def fake_cloud_result(prompt: str) -> dict:
    return {
        "success": True,
        "initial_route": "CLOUD",
        "final_route": "CLOUD",
        "fallback_used": False,

        "routing": {
            "privacy": {
                "privacy_level": "PUBLIC",
                "cloud_allowed": True,
            },

            "task": {
                "task_type": "STRUCTURED_OUTPUT",
            },

            "complexity": {
                "complexity_score": 1,
                "complexity_level": "LOW",
            },

            "reasons": [
                "Cloud model preferred."
            ],
        },

        "model_result": {
            "model": "openai/gpt-oss-120b",
            "execution": "CLOUD",
            "response": '{"names": ["Alice", "Bob"]}',
            "total_time_seconds": 0.4,
        },

        "validation": {
            "valid": True,
        },

        "error": None,
    }


def fake_confidential_result(prompt: str) -> dict:
    return {
        "success": True,
        "initial_route": "LOCAL",
        "final_route": "LOCAL",
        "fallback_used": False,

        "routing": {
            "privacy": {
                "privacy_level": "CONFIDENTIAL",
                "cloud_allowed": False,
            },

            "task": {
                "task_type": "GENERAL",
            },

            "complexity": {
                "complexity_score": 1,
                "complexity_level": "LOW",
            },

            "reasons": [
                "Cloud blocked by privacy policy."
            ],
        },

        "model_result": {
            "model": "gemma3:4b",
            "execution": "LOCAL",
            "response": "Protected local response.",
            "total_time_seconds": 0.5,
        },

        "validation": {
            "valid": True,
        },

        "error": None,
    }


# ---------------------------------------------------------
# Public endpoints
# ---------------------------------------------------------

def test_root_endpoint():
    response = client.get("/")

    assert response.status_code == 200


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "healthy"


# ---------------------------------------------------------
# Authentication
# ---------------------------------------------------------

def test_chat_without_api_key_is_rejected():
    response = client.post(
        "/v1/chat",
        json={
            "prompt": "Explain APIs."
        },
    )

    assert response.status_code == 401

    assert (
        response.json()["detail"]
        == "API key required."
    )


def test_chat_with_wrong_api_key_is_rejected():
    response = client.post(
        "/v1/chat",
        headers={
            "X-API-Key": "wrong-key"
        },
        json={
            "prompt": "Explain APIs."
        },
    )

    assert response.status_code == 401

    assert (
        response.json()["detail"]
        == "Invalid API key."
    )


# ---------------------------------------------------------
# Input validation
# ---------------------------------------------------------

def test_empty_prompt_is_rejected():
    response = client.post(
        "/v1/chat",
        headers=auth_headers(),
        json={
            "prompt": ""
        },
    )

    assert response.status_code == 422


# ---------------------------------------------------------
# Routing
# ---------------------------------------------------------

def test_public_local_request(monkeypatch):
    monkeypatch.setattr(
        api.routes,
        "process_request",
        fake_local_result,
    )

    response = client.post(
        "/v1/chat",
        headers=auth_headers(),
        json={
            "prompt": "Explain what an API is."
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["initial_route"] == "LOCAL"
    assert data["execution"] == "LOCAL"
    assert data["model"] == "gemma3:4b"


def test_public_cloud_request(monkeypatch):
    monkeypatch.setattr(
        api.routes,
        "process_request",
        fake_cloud_result,
    )

    response = client.post(
        "/v1/chat",
        headers=auth_headers(),
        json={
            "prompt": (
                "Return Alice and Bob as valid JSON."
            )
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["initial_route"] == "CLOUD"
    assert data["execution"] == "CLOUD"


def test_confidential_request_stays_local(
    monkeypatch,
):
    monkeypatch.setattr(
        api.routes,
        "process_request",
        fake_confidential_result,
    )

    response = client.post(
        "/v1/chat",
        headers=auth_headers(),
        json={
            "prompt": (
                "Customer ID: CUST-9281. "
                "Explain what happens next."
            )
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["privacy_level"] == "CONFIDENTIAL"
    assert data["cloud_allowed"] is False
    assert data["final_route"] == "LOCAL"