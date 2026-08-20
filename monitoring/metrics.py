import json
import os
from datetime import datetime, timezone
from pathlib import Path


# ---------------------------------------------------------
# Cloud pricing configuration
#
# These can later be placed in .env so pricing changes
# do not require code changes.
# ---------------------------------------------------------

CLOUD_INPUT_COST_PER_MILLION = float(
    os.getenv(
        "CLOUD_INPUT_COST_PER_MILLION",
        "0.15",
    )
)

CLOUD_OUTPUT_COST_PER_MILLION = float(
    os.getenv(
        "CLOUD_OUTPUT_COST_PER_MILLION",
        "0.60",
    )
)


def estimate_cloud_cost(
    input_tokens: int | None,
    output_tokens: int | None,
) -> float:
    """
    Estimate cloud inference cost.

    Local requests always have $0 API cost.
    """

    input_tokens = input_tokens or 0
    output_tokens = output_tokens or 0

    input_cost = (
        input_tokens
        / 1_000_000
        * CLOUD_INPUT_COST_PER_MILLION
    )

    output_cost = (
        output_tokens
        / 1_000_000
        * CLOUD_OUTPUT_COST_PER_MILLION
    )

    return round(
        input_cost + output_cost,
        8,
    )


def build_metric_record(
    result: dict,
) -> dict:
    """
    Convert a gateway result into a privacy-safe
    monitoring record.

    IMPORTANT:
    Raw prompts and model responses are intentionally
    excluded.
    """

    routing = result.get(
        "routing",
        {},
    )

    privacy = routing.get(
        "privacy",
        {},
    )

    task = routing.get(
        "task",
        {},
    )

    complexity = routing.get(
        "complexity",
        {},
    )

    model_result = result.get(
        "model_result"
    ) or {}

    validation = result.get(
        "validation"
    ) or {}

    execution = model_result.get(
        "execution"
    )

    input_tokens = model_result.get(
        "input_tokens"
    )

    output_tokens = model_result.get(
        "output_tokens"
    )

    # -----------------------------------------------------
    # Cloud cost
    # -----------------------------------------------------

    if execution == "CLOUD":

        cloud_cost = estimate_cloud_cost(
            input_tokens,
            output_tokens,
        )

    else:

        cloud_cost = 0.0

    # -----------------------------------------------------
    # Privacy-safe metric record
    # -----------------------------------------------------

    return {
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),

        "success": result.get(
            "success",
            False,
        ),

        "privacy_level": privacy.get(
            "privacy_level"
        ),

        "cloud_allowed": privacy.get(
            "cloud_allowed"
        ),

        "detected_sensitive_types": privacy.get(
            "detected_types",
            [],
        ),

        "task_type": task.get(
            "task_type"
        ),

        "complexity_score": complexity.get(
            "complexity_score"
        ),

        "complexity_level": complexity.get(
            "complexity_level"
        ),

        "initial_route": result.get(
            "initial_route"
        ),

        "final_route": result.get(
            "final_route"
        ),

        "fallback_used": result.get(
            "fallback_used",
            False,
        ),

        "model": model_result.get(
            "model"
        ),

        "execution": execution,

        "latency_seconds": model_result.get(
            "total_time_seconds"
        ),

        "input_tokens": input_tokens,

        "output_tokens": output_tokens,

        "estimated_cloud_cost_usd": cloud_cost,

        "validation_passed": validation.get(
            "valid"
        ),

        "strict_json_valid": validation.get(
            "strict_json_valid"
        ),

        "recoverable_json": validation.get(
            "recoverable_json"
        ),
    }


def record_metrics(
    result: dict,
    log_file: str = "logs/gateway_metrics.jsonl",
) -> dict:
    """
    Append one gateway execution record to a JSONL file.

    Each line represents one request.

    No prompt or response content is stored.
    """

    record = build_metric_record(
        result
    )

    path = Path(
        log_file
    )

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with path.open(
        "a",
        encoding="utf-8",
    ) as file:

        file.write(
            json.dumps(
                record,
                ensure_ascii=False,
            )
            + "\n"
        )

    return record


# ---------------------------------------------------------
# Manual test
# ---------------------------------------------------------

if __name__ == "__main__":

    example_result = {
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
        },

        "validation": {
            "valid": True,
            "strict_json_valid": None,
            "recoverable_json": None,
        },
    }

    record = record_metrics(
        example_result
    )

    print("\nMETRIC RECORD")
    print("=" * 60)

    print(
        json.dumps(
            record,
            indent=2,
        )
    )