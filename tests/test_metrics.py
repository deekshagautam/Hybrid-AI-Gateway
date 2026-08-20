import json

from monitoring.metrics import (
    build_metric_record,
    estimate_cloud_cost,
    record_metrics,
)


def make_cloud_result():
    return {
        "success": True,
        "initial_route": "LOCAL",
        "final_route": "CLOUD",
        "fallback_used": True,

        "routing": {
            "privacy": {
                "privacy_level": "PUBLIC",
                "cloud_allowed": True,
                "detected_types": [],
            },

            "task": {
                "task_type": "REASONING",
            },

            "complexity": {
                "complexity_score": 4,
                "complexity_level": "HIGH",
            },
        },

        "model_result": {
            "model": "openai/gpt-oss-120b",
            "execution": "CLOUD",
            "total_time_seconds": 0.52,
            "input_tokens": 120,
            "output_tokens": 60,
            "response": "This must never appear in metrics.",
        },

        "validation": {
            "valid": True,
            "strict_json_valid": None,
            "recoverable_json": None,
        },

        "error": None,
    }


def make_local_result():
    return {
        "success": True,
        "initial_route": "LOCAL",
        "final_route": "LOCAL",
        "fallback_used": False,

        "routing": {
            "privacy": {
                "privacy_level": "CONFIDENTIAL",
                "cloud_allowed": False,
                "detected_types": [
                    "customer_id",
                ],
            },

            "task": {
                "task_type": "GENERAL",
            },

            "complexity": {
                "complexity_score": 1,
                "complexity_level": "LOW",
            },
        },

        "model_result": {
            "model": "gemma3:4b",
            "execution": "LOCAL",
            "total_time_seconds": 1.2,
            "input_tokens": 20,
            "output_tokens": 15,
            "response": "Sensitive local response.",
        },

        "validation": {
            "valid": True,
            "strict_json_valid": None,
            "recoverable_json": None,
        },

        "error": None,
    }


def test_cloud_cost_calculation():
    cost = estimate_cloud_cost(
        input_tokens=120,
        output_tokens=60,
    )

    assert cost == 0.000054


def test_cloud_execution_has_cost():
    record = build_metric_record(
        make_cloud_result()
    )

    assert (
        record["execution"]
        == "CLOUD"
    )

    assert (
        record["estimated_cloud_cost_usd"]
        == 0.000054
    )


def test_local_execution_has_zero_api_cost():
    record = build_metric_record(
        make_local_result()
    )

    assert (
        record["execution"]
        == "LOCAL"
    )

    assert (
        record["estimated_cloud_cost_usd"]
        == 0.0
    )


def test_metric_record_does_not_store_content():
    record = build_metric_record(
        make_local_result()
    )

    # Privacy requirement:
    # monitoring must never contain raw content.

    assert "prompt" not in record
    assert "response" not in record
    assert "raw_response" not in record

    serialized = json.dumps(
        record
    )

    assert (
        "Sensitive local response."
        not in serialized
    )


def test_record_metrics_writes_jsonl(
    tmp_path,
):
    log_file = (
        tmp_path
        / "gateway_metrics.jsonl"
    )

    record_metrics(
        make_cloud_result(),
        log_file=str(log_file),
    )

    assert log_file.exists()

    lines = log_file.read_text(
        encoding="utf-8"
    ).splitlines()

    assert len(lines) == 1

    stored_record = json.loads(
        lines[0]
    )

    assert (
        stored_record["execution"]
        == "CLOUD"
    )

    assert (
        stored_record["fallback_used"]
        is True
    )

    assert "prompt" not in stored_record
    assert "response" not in stored_record