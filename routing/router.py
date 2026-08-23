from config.policy import load_routing_policy
from routing.privacy import analyze_privacy
from routing.task_classifier import classify_task
from routing.complexity import estimate_complexity


ROUTE_LOCAL = "LOCAL"
ROUTE_CLOUD = "CLOUD"


def _build_decision(
    route: str,
    privacy: dict,
    task: dict,
    complexity: dict,
    reasons: list[str],
    policy_version: int,
) -> dict:
    """
    Build a consistent routing-decision response.
    """

    return {
        "route": route,
        "privacy": privacy,
        "task": task,
        "complexity": complexity,
        "reasons": reasons,
        "policy_version": policy_version,
    }


def route_request(
    text: str,
    declared_level: str | None = None,
) -> dict:
    """
    Decide whether a request should be processed
    locally or in the cloud.

    Routing priority:

    1. Privacy hard gate
    2. Special capability signals
    3. Reasoning complexity
    4. General complexity
    5. Task-specific preference
    6. Default route

    Routing preferences come from
    config/routing_policy.yaml.

    Privacy always overrides every other rule.
    """

    # -----------------------------------------------------
    # Load routing policy
    # -----------------------------------------------------

    policy = load_routing_policy()

    # -----------------------------------------------------
    # Analyze request locally
    # -----------------------------------------------------

    privacy = analyze_privacy(
        text,
        declared_level=declared_level,
    )

    task = classify_task(text)

    complexity = estimate_complexity(text)

    task_type = task["task_type"]

    complexity_score = complexity[
        "complexity_score"
    ]

    complexity_signals = complexity[
        "signals"
    ]

    # -----------------------------------------------------
    # RULE 1:
    # Privacy is the hard gate.
    #
    # No configurable routing preference may override it.
    # -----------------------------------------------------

    if not privacy["cloud_allowed"]:

        reasons = list(
            privacy["reasons"]
        )

        reasons.append(
            "Privacy policy requires local processing."
        )

        return _build_decision(
            route=ROUTE_LOCAL,
            privacy=privacy,
            task=task,
            complexity=complexity,
            reasons=reasons,
            policy_version=policy.version,
        )

    # -----------------------------------------------------
    # RULE 2:
    # Special capability signals.
    #
    # Example:
    # multi_step_numeric_reasoning -> CLOUD
    # -----------------------------------------------------

    for signal in complexity_signals:

        signal_rule = policy.signal_rules.get(
            signal
        )

        if signal_rule:

            preferred_route = (
                signal_rule.preferred_route
            )

            return _build_decision(
                route=preferred_route,
                privacy=privacy,
                task=task,
                complexity=complexity,
                reasons=[
                    (
                        f"Routing signal "
                        f"'{signal}' detected."
                    ),
                    (
                        f"Policy prefers "
                        f"{preferred_route} "
                        f"for this signal."
                    ),
                ],
                policy_version=policy.version,
            )

    # -----------------------------------------------------
    # RULE 3:
    # Reasoning policy.
    # -----------------------------------------------------

    if (
        task_type == "REASONING"
        and complexity_score
        >= policy.reasoning.cloud_min_complexity_score
    ):

        preferred_route = (
            policy.reasoning.preferred_route
        )

        return _build_decision(
            route=preferred_route,
            privacy=privacy,
            task=task,
            complexity=complexity,
            reasons=[
                (
                    "Reasoning task reached the "
                    "configured complexity threshold."
                ),
                (
                    f"Policy prefers "
                    f"{preferred_route} "
                    f"for qualifying reasoning tasks."
                ),
            ],
            policy_version=policy.version,
        )

    # -----------------------------------------------------
    # RULE 4:
    # General high-complexity policy.
    # -----------------------------------------------------

    if (
        complexity_score
        >= policy.complexity.cloud_min_score
    ):

        return _build_decision(
            route=ROUTE_CLOUD,
            privacy=privacy,
            task=task,
            complexity=complexity,
            reasons=[
                (
                    "Request reached the configured "
                    "high-complexity threshold."
                ),
                (
                    "Cloud processing is permitted "
                    "by privacy policy."
                ),
            ],
            policy_version=policy.version,
        )

    # -----------------------------------------------------
    # RULE 5:
    # Task-specific policy.
    # -----------------------------------------------------

    task_rule = policy.task_rules.get(
        task_type
    )

    if task_rule:

        preferred_route = (
            task_rule.preferred_route
        )

        return _build_decision(
            route=preferred_route,
            privacy=privacy,
            task=task,
            complexity=complexity,
            reasons=[
                (
                    f"Task classified as "
                    f"{task_type}."
                ),
                (
                    f"Routing policy prefers "
                    f"{preferred_route} "
                    f"for this task type."
                ),
            ],
            policy_version=policy.version,
        )

    # -----------------------------------------------------
    # RULE 6:
    # Default policy.
    # -----------------------------------------------------

    return _build_decision(
        route=policy.default_route,
        privacy=privacy,
        task=task,
        complexity=complexity,
        reasons=[
            (
                "No higher-priority routing rule "
                "was triggered."
            ),
            (
                f"Using configured default route: "
                f"{policy.default_route}."
            ),
        ],
        policy_version=policy.version,
    )


# ---------------------------------------------------------
# Manual test
# ---------------------------------------------------------

if __name__ == "__main__":

    examples = [
        (
            "Explain what an API is.",
            None,
        ),

        (
            "Summarize this architecture document.",
            "CONFIDENTIAL",
        ),

        (
            "Return the names Alice and Bob as valid JSON.",
            None,
        ),

        (
            "Customer ID: CUST-9281. "
            "Return the details as valid JSON.",
            "PUBLIC",
        ),

        (
            """
            A store has 200 units.
            First it sells 25 percent.
            Then 30 new units arrive.
            Finally one third of the current stock is shipped.
            How many units remain?
            """,
            None,
        ),
    ]

    for request, declared_level in examples:

        result = route_request(
            request,
            declared_level=declared_level,
        )

        print(
            "\n" + "=" * 60
        )

        print("REQUEST:")
        print(
            request.strip()
        )

        print(
            "\nDECLARED:",
            declared_level,
        )

        print(
            "PRIVACY:",
            result["privacy"]["privacy_level"],
        )

        print(
            "CLOUD ALLOWED:",
            result["privacy"]["cloud_allowed"],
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

        print(
            "POLICY VERSION:",
            result["policy_version"],
        )

        print("REASONS:")

        for reason in result["reasons"]:
            print(
                "-",
                reason,
            )