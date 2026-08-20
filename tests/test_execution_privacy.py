import app


def fake_local_response(prompt: str) -> dict:
    """
    Fake local model response.

    Prevents the test from actually calling Ollama.
    """

    return {
        "success": True,
        "model": "fake-local-model",
        "execution": "LOCAL",
        "response": "Local response",
        "total_time_seconds": 0.01,
        "input_tokens": 10,
        "output_tokens": 5,
        "tokens_per_second": 50.0,
        "error": None,
    }


def fake_cloud_response(prompt: str) -> dict:
    """
    Fake cloud model response.

    Used only when cloud execution is expected.
    """

    return {
        "success": True,
        "model": "fake-cloud-model",
        "execution": "CLOUD",
        "response": '{"names": ["Alice", "Bob"]}',
        "total_time_seconds": 0.01,
        "input_tokens": 10,
        "output_tokens": 5,
        "tokens_per_second": 500.0,
        "error": None,
    }


def cloud_must_not_be_called(prompt: str):
    """
    Fail immediately if a protected request
    reaches the cloud execution function.
    """

    raise AssertionError(
        "SECURITY FAILURE: cloud model was called "
        "for a privacy-protected request."
    )


def test_confidential_request_never_calls_cloud(monkeypatch):

    monkeypatch.setattr(
        app,
        "generate_local",
        fake_local_response,
    )

    monkeypatch.setattr(
        app,
        "generate_cloud",
        cloud_must_not_be_called,
    )

    result = app.process_request(
        """
        Customer ID: CUST-9281.
        Compare these account options and
        determine which one is better.
        """
    )

    assert result["success"] is True

    assert result["initial_route"] == "LOCAL"
    assert result["final_route"] == "LOCAL"
    assert result["fallback_used"] is False

    assert (
        result["routing"]["privacy"]["privacy_level"]
        == "CONFIDENTIAL"
    )

    assert (
        result["routing"]["privacy"]["cloud_allowed"]
        is False
    )

    assert (
        result["model_result"]["execution"]
        == "LOCAL"
    )


def test_restricted_request_never_calls_cloud(monkeypatch):

    monkeypatch.setattr(
        app,
        "generate_local",
        fake_local_response,
    )

    monkeypatch.setattr(
        app,
        "generate_cloud",
        cloud_must_not_be_called,
    )

    result = app.process_request(
        """
        API key: gsk_exampleSecretKey123456

        Analyze why this API integration is failing.
        """
    )

    assert result["success"] is True

    assert result["initial_route"] == "LOCAL"
    assert result["final_route"] == "LOCAL"
    assert result["fallback_used"] is False

    assert (
        result["routing"]["privacy"]["privacy_level"]
        == "RESTRICTED"
    )

    assert (
        result["routing"]["privacy"]["cloud_allowed"]
        is False
    )

    assert (
        result["model_result"]["execution"]
        == "LOCAL"
    )


def test_confidential_json_request_never_calls_cloud(
    monkeypatch,
):

    monkeypatch.setattr(
        app,
        "generate_local",
        lambda prompt: {
            "success": True,
            "model": "fake-local-model",
            "execution": "LOCAL",
            "response": '{"customer": "protected"}',
            "total_time_seconds": 0.01,
            "input_tokens": 10,
            "output_tokens": 5,
            "tokens_per_second": 50.0,
            "error": None,
        },
    )

    monkeypatch.setattr(
        app,
        "generate_cloud",
        cloud_must_not_be_called,
    )

    result = app.process_request(
        """
        Customer ID: CUST-9281
        Email: customer@example.com

        Return these customer details as valid JSON.
        """
    )

    assert (
        result["routing"]["task"]["task_type"]
        == "STRUCTURED_OUTPUT"
    )

    assert (
        result["routing"]["privacy"]["cloud_allowed"]
        is False
    )

    assert result["initial_route"] == "LOCAL"
    assert result["final_route"] == "LOCAL"
    assert result["fallback_used"] is False

    assert (
        result["model_result"]["execution"]
        == "LOCAL"
    )


def test_public_structured_request_can_call_cloud(
    monkeypatch,
):

    monkeypatch.setattr(
        app,
        "generate_cloud",
        fake_cloud_response,
    )

    result = app.process_request(
        "Return the names Alice and Bob as valid JSON."
    )

    assert result["success"] is True

    assert result["initial_route"] == "CLOUD"
    assert result["final_route"] == "CLOUD"
    assert result["fallback_used"] is False

    assert (
        result["routing"]["privacy"]["cloud_allowed"]
        is True
    )

    assert (
        result["model_result"]["execution"]
        == "CLOUD"
    )