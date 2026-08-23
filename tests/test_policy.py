from config.policy import load_routing_policy


def test_policy_loads():
    policy = load_routing_policy()

    assert policy is not None
    assert policy.version == 1


def test_default_route_is_local():
    policy = load_routing_policy()

    assert policy.default_route == "LOCAL"


def test_structured_output_prefers_cloud():
    policy = load_routing_policy()

    assert (
        policy.task_rules[
            "STRUCTURED_OUTPUT"
        ].preferred_route
        == "CLOUD"
    )


def test_reasoning_threshold():
    policy = load_routing_policy()

    assert (
        policy.reasoning.cloud_min_complexity_score
        == 3
    )

    assert (
        policy.reasoning.preferred_route
        == "CLOUD"
    )


def test_numeric_reasoning_prefers_cloud():
    policy = load_routing_policy()

    assert (
        policy.signal_rules[
            "multi_step_numeric_reasoning"
        ].preferred_route
        == "CLOUD"
    )


def test_high_complexity_threshold():
    policy = load_routing_policy()

    assert (
        policy.complexity.cloud_min_score
        == 4
    )