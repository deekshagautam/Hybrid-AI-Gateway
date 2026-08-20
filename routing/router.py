from routing.privacy import analyze_privacy
from routing.task_classifier import classify_task
from routing.complexity import estimate_complexity


ROUTE_LOCAL = "LOCAL"
ROUTE_CLOUD = "CLOUD"


def route_request(text: str) -> dict:
    """
    Decide whether a request should be handled
    by the local model or the cloud model.

    Routing priority:

    1. Privacy
    2. Task requirements
    3. Complexity
    4. Benchmark-informed model preference

    Privacy is always the hard gate.
    """

    # -----------------------------------------------------
    # Analyze request
    # -----------------------------------------------------

    privacy = analyze_privacy(text)
    task = classify_task(text)
    complexity = estimate_complexity(text)

    task_type = task["task_type"]
    complexity_score = complexity["complexity_score"]
    complexity_signals = complexity["signals"]

    reasons = []

    # -----------------------------------------------------
    # RULE 1:
    # Privacy always overrides everything else.
    # -----------------------------------------------------

    if not privacy["cloud_allowed"]:

        reasons.extend(privacy["reasons"])

        reasons.append(
            "Privacy policy requires local processing."
        )

        return {
            "route": ROUTE_LOCAL,
            "privacy": privacy,
            "task": task,
            "complexity": complexity,
            "reasons": reasons,
        }

    # -----------------------------------------------------
    # RULE 2:
    # Strict structured output currently favors cloud.
    #
    # Our benchmark showed much stronger raw JSON
    # compliance from the cloud model.
    # -----------------------------------------------------

    if task_type == "STRUCTURED_OUTPUT":

        reasons.append(
            "Structured machine-readable output requested."
        )

        reasons.append(
            "Cloud model preferred for strict output compliance."
        )

        return {
            "route": ROUTE_CLOUD,
            "privacy": privacy,
            "task": task,
            "complexity": complexity,
            "reasons": reasons,
        }

    # -----------------------------------------------------
    # RULE 3:
    # Multi-step numerical reasoning favors cloud.
    #
    # This was one of the main weaknesses found
    # in the local-model benchmark.
    # -----------------------------------------------------

    if "multi_step_numeric_reasoning" in complexity_signals:

        reasons.append(
            "Multi-step numerical reasoning detected."
        )

        reasons.append(
            "Cloud model preferred for higher reasoning reliability."
        )

        return {
            "route": ROUTE_CLOUD,
            "privacy": privacy,
            "task": task,
            "complexity": complexity,
            "reasons": reasons,
        }

    # -----------------------------------------------------
    # RULE 4:
    # Medium/high-complexity reasoning favors cloud.
    # -----------------------------------------------------

    if (
        task_type == "REASONING"
        and complexity_score >= 3
    ):

        reasons.append(
            "Reasoning task with medium or high complexity detected."
        )

        reasons.append(
            "Cloud model preferred for complex reasoning."
        )

        return {
            "route": ROUTE_CLOUD,
            "privacy": privacy,
            "task": task,
            "complexity": complexity,
            "reasons": reasons,
        }

    # -----------------------------------------------------
    # RULE 5:
    # Very complex public requests favor cloud,
    # regardless of broad task category.
    # -----------------------------------------------------

    if complexity_score >= 4:

        reasons.append(
            "High request complexity detected."
        )

        reasons.append(
            "Cloud processing allowed and preferred."
        )

        return {
            "route": ROUTE_CLOUD,
            "privacy": privacy,
            "task": task,
            "complexity": complexity,
            "reasons": reasons,
        }

    # -----------------------------------------------------
    # RULE 6:
    # Default to local.
    #
    # Simple tasks are where our benchmark showed
    # the small local model was often good enough.
    # -----------------------------------------------------

    reasons.append(
        "No privacy restriction requires cloud processing."
    )

    reasons.append(
        "Task is within the local model's preferred capability range."
    )

    reasons.append(
        "Local processing avoids unnecessary cloud usage."
    )

    return {
        "route": ROUTE_LOCAL,
        "privacy": privacy,
        "task": task,
        "complexity": complexity,
        "reasons": reasons,
    }


# ---------------------------------------------------------
# Manual test
# ---------------------------------------------------------

if __name__ == "__main__":

    examples = [
        # Simple public request
        "Explain what an API is.",

        # Simple extraction
        "Extract the invoice number from this text.",

        # Structured output
        "Return the customer details as valid JSON.",

        # Complex numerical reasoning
        """
        A store has 200 units.
        First it sells 25 percent.
        Then 30 new units arrive.
        Finally one third of the current stock is shipped.
        How many units remain?
        """,

        # Confidential request
        """
        Customer ID: CUST-9281.
        Compare the available account options
        and determine which one is best.
        """,

        # Restricted request
        """
        API key: gsk_exampleSecretKey123456

        Analyze why this API call is failing.
        """,
    ]

    for request in examples:

        result = route_request(request)

        print("\n" + "=" * 60)

        print("REQUEST:")
        print(request.strip())

        print(
            "\nPRIVACY:",
            result["privacy"]["privacy_level"],
        )

        print(
            "TASK:",
            result["task"]["task_type"],
        )

        print(
            "COMPLEXITY:",
            result["complexity"]["complexity_score"],
            result["complexity"]["complexity_level"],
        )

        print(
            "ROUTE:",
            result["route"],
        )

        print("REASONS:")

        for reason in result["reasons"]:
            print("-", reason)