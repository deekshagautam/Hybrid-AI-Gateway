import routing.router

from config.policy import RoutingPolicy


def make_custom_policy(
    general_route: str = "LOCAL",
) -> RoutingPolicy:
    """
    Create a temporary routing policy for testing.

    This does NOT modify the real routing_policy.yaml file.
    """

    return RoutingPolicy.model_validate(
        {
            "version": 99,

            "default_route": "LOCAL",

            "task_rules": {
                "STRUCTURED_OUTPUT": {
                    "preferred_route": "CLOUD",
                },

                "EXTRACTION": {
                    "preferred_route": "LOCAL",
                },

                "GROUNDED_QA": {
                    "preferred_route": "LOCAL",
                },

                "SUMMARIZATION": {
                    "preferred_route": "LOCAL",
                },

                "CALCULATION": {
                    "preferred_route": "LOCAL",
                },

                "GENERAL": {
                    "preferred_route": general_route,
                },
            },

            "reasoning": {
                "preferred_route": "CLOUD",
                "cloud_min_complexity_score": 3,
            },

            "complexity": {
                "cloud_min_score": 4,
            },

            "signal_rules": {
                "multi_step_numeric_reasoning": {
                    "preferred_route": "CLOUD",
                }
            },
        }
    )


def test_policy_can_change_general_route_to_cloud(
    monkeypatch,
):
    """
    Prove that changing configuration changes routing
    without modifying router.py.
    """

    custom_policy = make_custom_policy(
        general_route="CLOUD"
    )

    monkeypatch.setattr(
        routing.router,
        "load_routing_policy",
        lambda: custom_policy,
    )

    result = routing.router.route_request(
        "Explain what an API is."
    )

    assert result["route"] == "CLOUD"

    assert (
        result["policy_version"]
        == 99
    )


def test_policy_can_change_general_route_back_to_local(
    monkeypatch,
):
    custom_policy = make_custom_policy(
        general_route="LOCAL"
    )

    monkeypatch.setattr(
        routing.router,
        "load_routing_policy",
        lambda: custom_policy,
    )

    result = routing.router.route_request(
        "Explain what an API is."
    )

    assert result["route"] == "LOCAL"


def test_privacy_still_overrides_cloud_policy(
    monkeypatch,
):
    """
    Even if configuration says GENERAL → CLOUD,
    confidential information must remain local.
    """

    custom_policy = make_custom_policy(
        general_route="CLOUD"
    )

    monkeypatch.setattr(
        routing.router,
        "load_routing_policy",
        lambda: custom_policy,
    )

    result = routing.router.route_request(
        """
        Customer ID: CUST-9281.
        Explain what happens next.
        """
    )

    assert (
        result["privacy"]["privacy_level"]
        == "CONFIDENTIAL"
    )

    assert (
        result["privacy"]["cloud_allowed"]
        is False
    )

    assert result["route"] == "LOCAL"