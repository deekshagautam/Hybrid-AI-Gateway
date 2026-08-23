import sys

from routing.router import route_request
from models.local import generate_local
from models.cloud import generate_cloud
from validation.response_validator import validate_response
from monitoring.metrics import record_metrics


# ---------------------------------------------------------
# Response validation helpers
# ---------------------------------------------------------

def _validate_model_result(
    model_result: dict,
    task_type: str,
) -> dict:
    """
    Validate the response returned by a model.
    """

    response = model_result.get(
        "response"
    )

    return validate_response(
        response=response,
        task_type=task_type,
    )


def _apply_recovered_response(
    model_result: dict,
    validation: dict,
) -> dict:
    """
    Replace a recoverable response with its normalized form.

    Example:
    Markdown-wrapped JSON becomes raw JSON.

    The original model output is preserved in raw_response.
    """

    updated_result = model_result.copy()

    updated_result["raw_response"] = (
        model_result.get(
            "response"
        )
    )

    updated_result["response"] = (
        validation[
            "normalized_response"
        ]
    )

    return updated_result


# ---------------------------------------------------------
# Core gateway execution
# ---------------------------------------------------------

def _process_request_core(
    prompt: str,
    data_classification: str | None = None,
) -> dict:
    """
    Analyze, route, execute, validate and, when permitted,
    fall back between local and cloud models.

    Caller-declared data classification is passed to
    the Privacy Guard.

    Privacy is always enforced before any cloud call.
    """

    # -----------------------------------------------------
    # 1. Routing decision
    # -----------------------------------------------------

    # Keep the one-argument call when no explicit
    # classification is supplied. This also preserves
    # compatibility with existing mocked tests.

    if data_classification is None:

        decision = route_request(
            prompt
        )

    else:

        decision = route_request(
            prompt,
            declared_level=data_classification,
        )

    initial_route = decision[
        "route"
    ]

    task_type = decision[
        "task"
    ][
        "task_type"
    ]

    cloud_allowed = decision[
        "privacy"
    ][
        "cloud_allowed"
    ]

    # -----------------------------------------------------
    # 2. Execute initially selected model
    # -----------------------------------------------------

    if initial_route == "LOCAL":

        initial_result = generate_local(
            prompt
        )

    elif initial_route == "CLOUD":

        # Defensive privacy check immediately before
        # sending anything outside the local machine.

        if not cloud_allowed:

            return {
                "success": False,
                "initial_route": initial_route,
                "final_route": "BLOCKED",
                "fallback_used": False,
                "routing": decision,
                "model_result": None,
                "validation": None,
                "error": (
                    "Cloud execution blocked by "
                    "privacy policy."
                ),
            }

        initial_result = generate_cloud(
            prompt
        )

    else:

        return {
            "success": False,
            "initial_route": initial_route,
            "final_route": initial_route,
            "fallback_used": False,
            "routing": decision,
            "model_result": None,
            "validation": None,
            "error": (
                f"Unknown route: {initial_route}"
            ),
        }

    # -----------------------------------------------------
    # 3. Handle initial model execution failure
    # -----------------------------------------------------

    if not initial_result["success"]:

        # Local failed and cloud is permitted.

        if (
            initial_route == "LOCAL"
            and cloud_allowed
        ):

            cloud_result = generate_cloud(
                prompt
            )

            if not cloud_result["success"]:

                return {
                    "success": False,
                    "initial_route": "LOCAL",
                    "final_route": "CLOUD",
                    "fallback_used": True,
                    "routing": decision,
                    "model_result": cloud_result,
                    "validation": None,
                    "error": (
                        "Both local execution and "
                        "cloud fallback failed."
                    ),
                }

            cloud_validation = (
                _validate_model_result(
                    cloud_result,
                    task_type,
                )
            )

            # Cloud response passed validation.

            if cloud_validation["valid"]:

                return {
                    "success": True,
                    "initial_route": "LOCAL",
                    "final_route": "CLOUD",
                    "fallback_used": True,
                    "routing": decision,
                    "model_result": cloud_result,
                    "validation": cloud_validation,
                    "error": None,
                }

            # Cloud returned recoverable JSON.

            if cloud_validation.get(
                "recoverable_json"
            ):

                recovered_cloud_result = (
                    _apply_recovered_response(
                        cloud_result,
                        cloud_validation,
                    )
                )

                return {
                    "success": True,
                    "initial_route": "LOCAL",
                    "final_route": "CLOUD",
                    "fallback_used": True,
                    "routing": decision,
                    "model_result": recovered_cloud_result,
                    "validation": cloud_validation,
                    "error": None,
                }

            return {
                "success": False,
                "initial_route": "LOCAL",
                "final_route": "CLOUD",
                "fallback_used": True,
                "routing": decision,
                "model_result": cloud_result,
                "validation": cloud_validation,
                "error": (
                    "Cloud fallback response "
                    "failed validation."
                ),
            }

        # Local failed but privacy forbids cloud,
        # or the initially selected cloud model failed.

        return {
            "success": False,
            "initial_route": initial_route,
            "final_route": initial_route,
            "fallback_used": False,
            "routing": decision,
            "model_result": initial_result,
            "validation": None,
            "error": (
                initial_result["error"]
                or "Model execution failed."
            ),
        }

    # -----------------------------------------------------
    # 4. Validate initial model response
    # -----------------------------------------------------

    initial_validation = (
        _validate_model_result(
            initial_result,
            task_type,
        )
    )

    # -----------------------------------------------------
    # 5. Initial response passed validation
    # -----------------------------------------------------

    if initial_validation["valid"]:

        return {
            "success": True,
            "initial_route": initial_route,
            "final_route": initial_route,
            "fallback_used": False,
            "routing": decision,
            "model_result": initial_result,
            "validation": initial_validation,
            "error": None,
        }

    # -----------------------------------------------------
    # 6. Deterministically recoverable response
    #
    # Example:
    # fenced JSON -> raw JSON
    #
    # No second LLM call is necessary.
    # -----------------------------------------------------

    if initial_validation.get(
        "recoverable_json"
    ):

        recovered_result = (
            _apply_recovered_response(
                initial_result,
                initial_validation,
            )
        )

        return {
            "success": True,
            "initial_route": initial_route,
            "final_route": initial_route,
            "fallback_used": False,
            "routing": decision,
            "model_result": recovered_result,
            "validation": initial_validation,
            "error": None,
        }

    # -----------------------------------------------------
    # 7. Local response failed validation.
    #
    # Cloud fallback is permitted ONLY when
    # privacy policy allows it.
    # -----------------------------------------------------

    if (
        initial_route == "LOCAL"
        and cloud_allowed
    ):

        cloud_result = generate_cloud(
            prompt
        )

        if not cloud_result["success"]:

            return {
                "success": False,
                "initial_route": "LOCAL",
                "final_route": "CLOUD",
                "fallback_used": True,
                "routing": decision,
                "model_result": cloud_result,
                "validation": None,
                "error": (
                    "Local response failed validation "
                    "and cloud fallback failed."
                ),
            }

        cloud_validation = (
            _validate_model_result(
                cloud_result,
                task_type,
            )
        )

        # Cloud response passed validation.

        if cloud_validation["valid"]:

            return {
                "success": True,
                "initial_route": "LOCAL",
                "final_route": "CLOUD",
                "fallback_used": True,
                "routing": decision,
                "model_result": cloud_result,
                "validation": cloud_validation,
                "error": None,
            }

        # Cloud response is deterministically recoverable.

        if cloud_validation.get(
            "recoverable_json"
        ):

            recovered_cloud_result = (
                _apply_recovered_response(
                    cloud_result,
                    cloud_validation,
                )
            )

            return {
                "success": True,
                "initial_route": "LOCAL",
                "final_route": "CLOUD",
                "fallback_used": True,
                "routing": decision,
                "model_result": recovered_cloud_result,
                "validation": cloud_validation,
                "error": None,
            }

        return {
            "success": False,
            "initial_route": "LOCAL",
            "final_route": "CLOUD",
            "fallback_used": True,
            "routing": decision,
            "model_result": cloud_result,
            "validation": cloud_validation,
            "error": (
                "Both local and cloud responses "
                "failed validation."
            ),
        }

    # -----------------------------------------------------
    # 8. Validation failed and cloud is forbidden.
    #
    # Confidential/restricted information is NEVER
    # silently escalated to the cloud.
    # -----------------------------------------------------

    return {
        "success": False,
        "initial_route": initial_route,
        "final_route": initial_route,
        "fallback_used": False,
        "routing": decision,
        "model_result": initial_result,
        "validation": initial_validation,
        "error": (
            "Response failed validation and "
            "no permitted fallback is available."
        ),
    }


# ---------------------------------------------------------
# Public gateway function + monitoring
# ---------------------------------------------------------

def process_request(
    prompt: str,
    data_classification: str | None = None,
) -> dict:
    """
    Process one gateway request and automatically record
    privacy-safe operational metrics.

    Monitoring failures must never cause inference
    itself to fail.
    """

    result = _process_request_core(
        prompt,
        data_classification=data_classification,
    )

    try:

        record_metrics(
            result
        )

        result["metrics_recorded"] = True
        result["metrics_error"] = None

    except Exception as error:

        # Observability must never break inference.

        result["metrics_recorded"] = False
        result["metrics_error"] = str(
            error
        )

    return result


# ---------------------------------------------------------
# Terminal output
# ---------------------------------------------------------

def print_result(
    result: dict,
) -> None:
    """
    Print a readable gateway result.
    """

    print(
        "\n" + "=" * 65
    )

    print(
        "HYBRID AI GATEWAY"
    )

    print(
        "=" * 65
    )

    routing = result[
        "routing"
    ]

    privacy = routing[
        "privacy"
    ]

    print(
        "Privacy:",
        privacy["privacy_level"],
    )

    print(
        "Declared classification:",
        privacy.get(
            "declared_level"
        ),
    )

    print(
        "Cloud allowed:",
        privacy["cloud_allowed"],
    )

    print(
        "Task:",
        routing["task"]["task_type"],
    )

    print(
        "Complexity:",
        routing["complexity"]["complexity_score"],
        routing["complexity"]["complexity_level"],
    )

    print(
        "Initial route:",
        result["initial_route"],
    )

    print(
        "Final route:",
        result["final_route"],
    )

    print(
        "Fallback used:",
        result["fallback_used"],
    )

    # -----------------------------------------------------
    # Routing explanation
    # -----------------------------------------------------

    print(
        "\nRouting reasons:"
    )

    for reason in routing[
        "reasons"
    ]:

        print(
            "-",
            reason,
        )

    # -----------------------------------------------------
    # Validation
    # -----------------------------------------------------

    validation = result.get(
        "validation"
    )

    if validation:

        print(
            "\nValidation:"
        )

        print(
            "- Valid:",
            validation["valid"],
        )

        print(
            "- Strict JSON:",
            validation["strict_json_valid"],
        )

        print(
            "- Recoverable JSON:",
            validation["recoverable_json"],
        )

        for reason in validation[
            "reasons"
        ]:

            print(
                "-",
                reason,
            )

    # -----------------------------------------------------
    # Model execution
    # -----------------------------------------------------

    model_result = result.get(
        "model_result"
    )

    if model_result:

        print(
            "\nModel:",
            model_result["model"],
        )

        print(
            "Execution:",
            model_result["execution"],
        )

        print(
            "Latency:",
            model_result[
                "total_time_seconds"
            ],
            "seconds",
        )

        print(
            "\nResponse:"
        )

        print(
            model_result["response"]
        )

    # -----------------------------------------------------
    # Monitoring
    # -----------------------------------------------------

    print(
        "\nMetrics recorded:",
        result.get(
            "metrics_recorded",
            False,
        ),
    )

    if result.get(
        "metrics_error"
    ):

        print(
            "Metrics error:",
            result["metrics_error"],
        )

    # -----------------------------------------------------
    # Errors
    # -----------------------------------------------------

    if result.get(
        "error"
    ):

        print(
            "\nError:"
        )

        print(
            result["error"]
        )


# ---------------------------------------------------------
# Command-line interface
# ---------------------------------------------------------

if __name__ == "__main__":

    if len(sys.argv) < 2:

        print(
            'Usage: python app.py "your request here"'
        )

        sys.exit(1)

    prompt = " ".join(
        sys.argv[1:]
    )

    result = process_request(
        prompt
    )

    print_result(
        result
    )