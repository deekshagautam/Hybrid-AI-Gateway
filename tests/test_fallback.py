import app


def make_routing_decision(
    route="LOCAL",
    cloud_allowed=True,
    privacy_level="PUBLIC",
    task_type="GENERAL",
):
    """
    Create a fake routing decision so fallback behavior
    can be tested independently from the router.
    """

    return {
        "route": route,

        "privacy": {
            "privacy_level": privacy_level,
            "cloud_allowed": cloud_allowed,
            "detected_types": [],
            "reasons": [],
        },

        "task": {
            "task_type": task_type,
            "reason": "Test task.",
        },

        "complexity": {
            "complexity_score": 1,
            "complexity_level": "LOW",
            "signals": [],
            "reasons": [],
        },

        "reasons": [
            "Test routing decision."
        ],
    }


def successful_local_response(
    prompt: str,
) -> dict:
    return {
        "success": True,
        "model": "fake-local",
        "execution": "LOCAL",
        "response": "Valid local response.",
        "total_time_seconds": 0.01,
        "input_tokens": 10,
        "output_tokens": 5,
        "tokens_per_second": 50,
        "error": None,
    }


def empty_local_response(
    prompt: str,
) -> dict:
    return {
        "success": True,
        "model": "fake-local",
        "execution": "LOCAL",
        "response": "",
        "total_time_seconds": 0.01,
        "input_tokens": 10,
        "output_tokens": 0,
        "tokens_per_second": 0,
        "error": None,
    }


def failed_local_response(
    prompt: str,
) -> dict:
    return {
        "success": False,
        "model": "fake-local",
        "execution": "LOCAL",
        "response": None,
        "total_time_seconds": None,
        "input_tokens": None,
        "output_tokens": None,
        "tokens_per_second": None,
        "error": "Local model unavailable.",
    }


def successful_cloud_response(
    prompt: str,
) -> dict:
    return {
        "success": True,
        "model": "fake-cloud",
        "execution": "CLOUD",
        "response": "Valid cloud response.",
        "total_time_seconds": 0.01,
        "input_tokens": 10,
        "output_tokens": 5,
        "tokens_per_second": 500,
        "error": None,
    }


def cloud_must_not_be_called(
    prompt: str,
):
    raise AssertionError(
        "SECURITY FAILURE: Cloud was called "
        "for a protected request."
    )


# ---------------------------------------------------------
# Test 1:
# Valid local result should not trigger cloud.
# ---------------------------------------------------------

def test_valid_local_response_does_not_fallback(
    monkeypatch,
):

    monkeypatch.setattr(
        app,
        "route_request",
        lambda prompt: make_routing_decision(),
    )

    monkeypatch.setattr(
        app,
        "generate_local",
        successful_local_response,
    )

    monkeypatch.setattr(
        app,
        "generate_cloud",
        cloud_must_not_be_called,
    )

    result = app.process_request(
        "Explain what an API is."
    )

    assert result["success"] is True
    assert result["initial_route"] == "LOCAL"
    assert result["final_route"] == "LOCAL"
    assert result["fallback_used"] is False


# ---------------------------------------------------------
# Test 2:
# Invalid public local response should fall back to cloud.
# ---------------------------------------------------------

def test_invalid_public_local_response_falls_back_to_cloud(
    monkeypatch,
):

    monkeypatch.setattr(
        app,
        "route_request",
        lambda prompt: make_routing_decision(
            route="LOCAL",
            cloud_allowed=True,
        ),
    )

    monkeypatch.setattr(
        app,
        "generate_local",
        empty_local_response,
    )

    monkeypatch.setattr(
        app,
        "generate_cloud",
        successful_cloud_response,
    )

    result = app.process_request(
        "Explain distributed systems."
    )

    assert result["success"] is True
    assert result["initial_route"] == "LOCAL"
    assert result["final_route"] == "CLOUD"
    assert result["fallback_used"] is True

    assert (
        result["model_result"]["execution"]
        == "CLOUD"
    )


# ---------------------------------------------------------
# Test 3:
# Local execution failure can fall back when public.
# ---------------------------------------------------------

def test_local_execution_failure_falls_back_to_cloud(
    monkeypatch,
):

    monkeypatch.setattr(
        app,
        "route_request",
        lambda prompt: make_routing_decision(
            route="LOCAL",
            cloud_allowed=True,
        ),
    )

    monkeypatch.setattr(
        app,
        "generate_local",
        failed_local_response,
    )

    monkeypatch.setattr(
        app,
        "generate_cloud",
        successful_cloud_response,
    )

    result = app.process_request(
        "Explain distributed systems."
    )

    assert result["success"] is True
    assert result["final_route"] == "CLOUD"
    assert result["fallback_used"] is True


# ---------------------------------------------------------
# Test 4:
# Confidential request must NEVER fall back to cloud.
# ---------------------------------------------------------

def test_confidential_local_failure_never_calls_cloud(
    monkeypatch,
):

    monkeypatch.setattr(
        app,
        "route_request",
        lambda prompt: make_routing_decision(
            route="LOCAL",
            cloud_allowed=False,
            privacy_level="CONFIDENTIAL",
        ),
    )

    monkeypatch.setattr(
        app,
        "generate_local",
        empty_local_response,
    )

    monkeypatch.setattr(
        app,
        "generate_cloud",
        cloud_must_not_be_called,
    )

    result = app.process_request(
        "Customer ID: CUST-9281"
    )

    assert result["success"] is False
    assert result["initial_route"] == "LOCAL"
    assert result["final_route"] == "LOCAL"
    assert result["fallback_used"] is False


# ---------------------------------------------------------
# Test 5:
# Restricted request must NEVER fall back to cloud.
# ---------------------------------------------------------

def test_restricted_execution_failure_never_calls_cloud(
    monkeypatch,
):

    monkeypatch.setattr(
        app,
        "route_request",
        lambda prompt: make_routing_decision(
            route="LOCAL",
            cloud_allowed=False,
            privacy_level="RESTRICTED",
        ),
    )

    monkeypatch.setattr(
        app,
        "generate_local",
        failed_local_response,
    )

    monkeypatch.setattr(
        app,
        "generate_cloud",
        cloud_must_not_be_called,
    )

    result = app.process_request(
        "API key: secret"
    )

    assert result["success"] is False
    assert result["final_route"] == "LOCAL"
    assert result["fallback_used"] is False


# ---------------------------------------------------------
# Test 6:
# Recoverable JSON should be repaired without another call.
# ---------------------------------------------------------

def test_recoverable_json_is_repaired_without_fallback(
    monkeypatch,
):

    decision = make_routing_decision(
        route="LOCAL",
        cloud_allowed=True,
        task_type="STRUCTURED_OUTPUT",
    )

    def local_json_response(prompt: str):
        return {
            "success": True,
            "model": "fake-local",
            "execution": "LOCAL",
            "response": (
                '```json\n'
                '{"name": "Alice"}\n'
                '```'
            ),
            "total_time_seconds": 0.01,
            "input_tokens": 10,
            "output_tokens": 5,
            "tokens_per_second": 50,
            "error": None,
        }

    monkeypatch.setattr(
        app,
        "route_request",
        lambda prompt: decision,
    )

    monkeypatch.setattr(
        app,
        "generate_local",
        local_json_response,
    )

    monkeypatch.setattr(
        app,
        "generate_cloud",
        cloud_must_not_be_called,
    )

    result = app.process_request(
        "Return Alice as JSON."
    )

    assert result["success"] is True
    assert result["fallback_used"] is False

    assert (
        result["validation"]["recoverable_json"]
        is True
    )

    assert (
        result["model_result"]["response"]
        == '{"name": "Alice"}'
    )