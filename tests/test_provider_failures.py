from types import SimpleNamespace

import groq
import httpx

import app
import models.cloud
import models.local


def test_local_timeout_returns_safe_error(
    monkeypatch,
):
    """
    A local timeout should return a clean gateway error
    without exposing raw exception details.
    """

    def raise_timeout(
        *args,
        **kwargs,
    ):
        raise httpx.ReadTimeout(
            "sensitive internal timeout detail"
        )

    monkeypatch.setattr(
        models.local.local_client,
        "generate",
        raise_timeout,
    )

    result = models.local.generate_local(
        "Explain what an API is."
    )

    assert result["success"] is False

    assert (
        result["error_code"]
        == "LOCAL_TIMEOUT"
    )

    assert (
        result["error"]
        == "Local model request timed out."
    )

    assert (
        "sensitive internal timeout detail"
        not in result["error"]
    )


def test_local_unavailable_returns_safe_error(
    monkeypatch,
):
    """
    Ollama being unavailable should produce a
    predictable failure instead of exposing a traceback.
    """

    def raise_connection_error(
        *args,
        **kwargs,
    ):
        raise ConnectionError(
            "internal connection information"
        )

    monkeypatch.setattr(
        models.local.local_client,
        "generate",
        raise_connection_error,
    )

    result = models.local.generate_local(
        "Explain what an API is."
    )

    assert result["success"] is False

    assert (
        result["error_code"]
        == "LOCAL_UNAVAILABLE"
    )

    assert (
        result["error"]
        == "Local model service is unavailable."
    )


def test_cloud_timeout_returns_safe_error(
    monkeypatch,
):
    """
    A Groq timeout should become CLOUD_TIMEOUT.

    The test uses a fake Groq client so it does not
    require a real GROQ_API_KEY.
    """

    request = httpx.Request(
        "POST",
        "https://api.groq.com/test",
    )

    def raise_timeout(
        *args,
        **kwargs,
    ):
        raise groq.APITimeoutError(
            request
        )

    fake_client = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(
                create=raise_timeout,
            )
        )
    )

    monkeypatch.setattr(
        models.cloud,
        "cloud_client",
        fake_client,
    )

    result = models.cloud.generate_cloud(
        "Explain distributed systems."
    )

    assert result["success"] is False

    assert (
        result["error_code"]
        == "CLOUD_TIMEOUT"
    )

    assert (
        result["error"]
        == "Cloud model request timed out."
    )


def test_cloud_connection_failure_returns_safe_error(
    monkeypatch,
):
    """
    Cloud network failures should not expose provider
    exception details.

    The test uses a fake Groq client so no real
    cloud credentials are required.
    """

    request = httpx.Request(
        "POST",
        "https://api.groq.com/test",
    )

    def raise_connection_error(
        *args,
        **kwargs,
    ):
        raise groq.APIConnectionError(
            message="private network detail",
            request=request,
        )

    fake_client = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(
                create=raise_connection_error,
            )
        )
    )

    monkeypatch.setattr(
        models.cloud,
        "cloud_client",
        fake_client,
    )

    result = models.cloud.generate_cloud(
        "Explain distributed systems."
    )

    assert result["success"] is False

    assert (
        result["error_code"]
        == "CLOUD_UNAVAILABLE"
    )

    assert (
        result["error"]
        == "Cloud model service is unavailable."
    )

    assert (
        "private network detail"
        not in result["error"]
    )


def test_confidential_local_timeout_never_calls_cloud(
    monkeypatch,
):
    """
    Security test:

    If a confidential request is forced local and the
    local model times out, the gateway must fail safely.

    It must never send the request to cloud.
    """

    def fake_local_timeout(
        prompt: str,
    ) -> dict:

        return {
            "success": False,
            "model": "gemma3:4b",
            "execution": "LOCAL",
            "response": None,
            "error": (
                "Local model request timed out."
            ),
            "error_code": "LOCAL_TIMEOUT",
            "total_time_seconds": None,
            "input_tokens": None,
            "output_tokens": None,
            "tokens_per_second": None,
        }

    def cloud_must_not_be_called(
        prompt: str,
    ):
        raise AssertionError(
            "SECURITY FAILURE: confidential request "
            "was sent to cloud after local timeout."
        )

    monkeypatch.setattr(
        app,
        "generate_local",
        fake_local_timeout,
    )

    monkeypatch.setattr(
        app,
        "generate_cloud",
        cloud_must_not_be_called,
    )

    result = app.process_request(
        "Summarize this architecture document.",
        data_classification="CONFIDENTIAL",
    )

    assert result["success"] is False

    assert (
        result[
            "routing"
        ][
            "privacy"
        ][
            "privacy_level"
        ]
        == "CONFIDENTIAL"
    )

    assert (
        result[
            "routing"
        ][
            "privacy"
        ][
            "cloud_allowed"
        ]
        is False
    )

    assert (
        result["initial_route"]
        == "LOCAL"
    )

    assert (
        result["final_route"]
        == "LOCAL"
    )

    assert (
        result["fallback_used"]
        is False
    )

    assert (
        result[
            "model_result"
        ][
            "error_code"
        ]
        == "LOCAL_TIMEOUT"
    )