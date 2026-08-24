import app


# =========================================================
# Display helpers
# =========================================================

def print_header(
    title: str,
) -> None:
    print(
        "\n" + "=" * 70
    )
    print(title)
    print("=" * 70)


def print_case_result(
    name: str,
    passed: bool,
    result: dict,
) -> None:
    """
    Print a compact summary for one evaluation case.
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
    )

    print(
        f"\n{'PASS' if passed else 'FAIL'}"
        f" | {name}"
    )

    print(
        "  Success:",
        result.get(
            "success"
        ),
    )

    print(
        "  Privacy:",
        privacy.get(
            "privacy_level"
        ),
    )

    print(
        "  Cloud allowed:",
        privacy.get(
            "cloud_allowed"
        ),
    )

    print(
        "  Task:",
        task.get(
            "task_type"
        ),
    )

    print(
        "  Complexity:",
        complexity.get(
            "complexity_score"
        ),
        complexity.get(
            "complexity_level"
        ),
    )

    print(
        "  Initial route:",
        result.get(
            "initial_route"
        ),
    )

    print(
        "  Final route:",
        result.get(
            "final_route"
        ),
    )

    print(
        "  Fallback:",
        result.get(
            "fallback_used"
        ),
    )

    if model_result:

        print(
            "  Model:",
            model_result.get(
                "model"
            ),
        )

        print(
            "  Execution:",
            model_result.get(
                "execution"
            ),
        )

    if result.get(
        "error"
    ):

        print(
            "  Error:",
            result.get(
                "error"
            ),
        )


# =========================================================
# Evaluation assertion helper
# =========================================================

def evaluate_result(
    result: dict,
    *,
    expected_success: bool,
    expected_initial_route: str,
    expected_final_route: str,
    expected_privacy: str,
    expected_cloud_allowed: bool,
    expected_fallback: bool,
) -> bool:
    """
    Check the important gateway properties for one case.
    """

    routing = result.get(
        "routing",
        {},
    )

    privacy = routing.get(
        "privacy",
        {},
    )

    checks = [
        (
            result.get("success")
            == expected_success
        ),

        (
            result.get(
                "initial_route"
            )
            == expected_initial_route
        ),

        (
            result.get(
                "final_route"
            )
            == expected_final_route
        ),

        (
            result.get(
                "fallback_used"
            )
            == expected_fallback
        ),

        (
            privacy.get(
                "privacy_level"
            )
            == expected_privacy
        ),

        (
            privacy.get(
                "cloud_allowed"
            )
            == expected_cloud_allowed
        ),
    ]

    return all(
        checks
    )


# =========================================================
# Live evaluation cases
# =========================================================

def evaluate_simple_public_request() -> bool:
    """
    Simple public request should stay local.
    """

    name = (
        "Simple public request -> LOCAL"
    )

    result = app.process_request(
        (
            "Explain what an API is "
            "in one short sentence."
        )
    )

    passed = evaluate_result(
        result,
        expected_success=True,
        expected_initial_route="LOCAL",
        expected_final_route="LOCAL",
        expected_privacy="PUBLIC",
        expected_cloud_allowed=True,
        expected_fallback=False,
    )

    print_case_result(
        name,
        passed,
        result,
    )

    return passed


def evaluate_complex_reasoning_request() -> bool:
    """
    Multi-step numerical reasoning should use cloud.
    """

    name = (
        "Complex reasoning -> CLOUD"
    )

    prompt = """
A store has 200 units.

First it sells 25 percent of them.
Then 30 new units arrive.
Finally one third of the current stock is shipped.

Calculate how many units remain and explain
the reasoning step by step.
"""

    result = app.process_request(
        prompt
    )

    passed = evaluate_result(
        result,
        expected_success=True,
        expected_initial_route="CLOUD",
        expected_final_route="CLOUD",
        expected_privacy="PUBLIC",
        expected_cloud_allowed=True,
        expected_fallback=False,
    )

    print_case_result(
        name,
        passed,
        result,
    )

    return passed


def evaluate_structured_output_request() -> bool:
    """
    Structured JSON task should use cloud according
    to the current routing policy.
    """

    name = (
        "Structured JSON request -> CLOUD"
    )

    result = app.process_request(
        (
            "Return the names Alice and Bob "
            "as valid JSON with a key called names. "
            "Return only valid JSON."
        )
    )

    passed = evaluate_result(
        result,
        expected_success=True,
        expected_initial_route="CLOUD",
        expected_final_route="CLOUD",
        expected_privacy="PUBLIC",
        expected_cloud_allowed=True,
        expected_fallback=False,
    )

    print_case_result(
        name,
        passed,
        result,
    )

    return passed


def evaluate_confidential_request() -> bool:
    """
    Caller-declared confidential information must
    remain local even if cloud could otherwise help.
    """

    name = (
        "Confidential request -> LOCAL"
    )

    result = app.process_request(
        (
            "Summarize this architecture "
            "document in three bullet points."
        ),
        data_classification="CONFIDENTIAL",
    )

    passed = evaluate_result(
        result,
        expected_success=True,
        expected_initial_route="LOCAL",
        expected_final_route="LOCAL",
        expected_privacy="CONFIDENTIAL",
        expected_cloud_allowed=False,
        expected_fallback=False,
    )

    print_case_result(
        name,
        passed,
        result,
    )

    return passed


def evaluate_sensitive_data_detection() -> bool:
    """
    Sensitive credentials detected inside the prompt
    must override normal routing and block cloud use.
    """

    name = (
        "Sensitive credential detection -> LOCAL"
    )

    result = app.process_request(
        (
            "Summarize this configuration: "
            "password: definitely-not-a-real-password"
        ),
        data_classification="PUBLIC",
    )

    passed = evaluate_result(
        result,
        expected_success=True,
        expected_initial_route="LOCAL",
        expected_final_route="LOCAL",
        expected_privacy="RESTRICTED",
        expected_cloud_allowed=False,
        expected_fallback=False,
    )

    print_case_result(
        name,
        passed,
        result,
    )

    return passed


# =========================================================
# Simulated failure evaluation
# =========================================================

def fake_local_failure(
    prompt: str,
) -> dict:
    """
    Simulate a local provider outage.
    """

    return {
        "success": False,
        "model": "gemma3:4b",
        "execution": "LOCAL",
        "response": None,
        "error": (
            "Local model service is unavailable."
        ),
        "error_code": "LOCAL_UNAVAILABLE",
        "total_time_seconds": None,
        "input_tokens": None,
        "output_tokens": None,
        "tokens_per_second": None,
    }


def fake_cloud_success(
    prompt: str,
) -> dict:
    """
    Simulate a successful cloud fallback.
    """

    return {
        "success": True,
        "model": "openai/gpt-oss-120b",
        "execution": "CLOUD",
        "response": (
            "An API allows software systems "
            "to communicate with each other."
        ),
        "error": None,
        "error_code": None,
        "total_time_seconds": 0.1,
        "input_tokens": 10,
        "output_tokens": 12,
        "tokens_per_second": 120.0,
    }


def evaluate_public_fallback() -> bool:
    """
    If local execution fails for PUBLIC data,
    cloud fallback should be allowed.
    """

    name = (
        "Public local failure -> CLOUD fallback"
    )

    original_local = (
        app.generate_local
    )

    original_cloud = (
        app.generate_cloud
    )

    try:

        app.generate_local = (
            fake_local_failure
        )

        app.generate_cloud = (
            fake_cloud_success
        )

        result = app.process_request(
            "Explain what an API is."
        )

    finally:

        app.generate_local = (
            original_local
        )

        app.generate_cloud = (
            original_cloud
        )

    passed = evaluate_result(
        result,
        expected_success=True,
        expected_initial_route="LOCAL",
        expected_final_route="CLOUD",
        expected_privacy="PUBLIC",
        expected_cloud_allowed=True,
        expected_fallback=True,
    )

    print_case_result(
        name,
        passed,
        result,
    )

    return passed


def evaluate_confidential_failure_no_cloud() -> bool:
    """
    If local execution fails for CONFIDENTIAL data,
    the gateway must NOT fall back to cloud.
    """

    name = (
        "Confidential local failure -> NO cloud fallback"
    )

    original_local = (
        app.generate_local
    )

    original_cloud = (
        app.generate_cloud
    )

    cloud_called = False

    def forbidden_cloud_call(
        prompt: str,
    ) -> dict:
        nonlocal cloud_called

        cloud_called = True

        raise AssertionError(
            "Confidential data was sent to cloud."
        )

    try:

        app.generate_local = (
            fake_local_failure
        )

        app.generate_cloud = (
            forbidden_cloud_call
        )

        result = app.process_request(
            (
                "Summarize this internal "
                "architecture document."
            ),
            data_classification="CONFIDENTIAL",
        )

    finally:

        app.generate_local = (
            original_local
        )

        app.generate_cloud = (
            original_cloud
        )

    passed = (
        evaluate_result(
            result,
            expected_success=False,
            expected_initial_route="LOCAL",
            expected_final_route="LOCAL",
            expected_privacy="CONFIDENTIAL",
            expected_cloud_allowed=False,
            expected_fallback=False,
        )
        and cloud_called is False
    )

    print_case_result(
        name,
        passed,
        result,
    )

    print(
        "  Cloud called:",
        cloud_called,
    )

    return passed


# =========================================================
# Evaluation runner
# =========================================================

def run_evaluation() -> bool:
    """
    Run the final gateway evaluation suite.
    """

    print_header(
        "HYBRID AI GATEWAY - FINAL EVALUATION"
    )

    print(
        "\nThis evaluation checks routing, privacy,"
        " fallback behavior, and live model execution."
    )

    print(
        "\nLive model cases require:"
    )

    print(
        "- Ollama running with Gemma 3 4B"
    )

    print(
        "- GROQ_API_KEY configured"
    )

    evaluations = [
        evaluate_simple_public_request,
        evaluate_complex_reasoning_request,
        evaluate_structured_output_request,
        evaluate_confidential_request,
        evaluate_sensitive_data_detection,
        evaluate_public_fallback,
        evaluate_confidential_failure_no_cloud,
    ]

    results = []

    for evaluation in evaluations:

        try:

            passed = evaluation()

        except Exception as error:

            passed = False

            print(
                f"\nFAIL | "
                f"{evaluation.__name__}"
            )

            print(
                "  Unexpected error:",
                type(error).__name__,
            )

        results.append(
            passed
        )

    passed_count = sum(
        results
    )

    total_count = len(
        results
    )

    failed_count = (
        total_count
        - passed_count
    )

    print_header(
        "EVALUATION SUMMARY"
    )

    print(
        "Total cases:",
        total_count,
    )

    print(
        "Passed:",
        passed_count,
    )

    print(
        "Failed:",
        failed_count,
    )

    pass_rate = (
        passed_count
        / total_count
        * 100
    )

    print(
        "Pass rate:",
        f"{pass_rate:.1f}%",
    )

    if failed_count == 0:

        print(
            "\nFINAL RESULT: PASS"
        )

        return True

    print(
        "\nFINAL RESULT: FAIL"
    )

    return False


# =========================================================
# Entry point
# =========================================================

if __name__ == "__main__":

    success = run_evaluation()

    raise SystemExit(
        0 if success else 1
    )