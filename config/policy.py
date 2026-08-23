from functools import lru_cache
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field


RouteName = Literal["LOCAL", "CLOUD"]


class TaskRule(BaseModel):
    preferred_route: RouteName


class ReasoningPolicy(BaseModel):
    preferred_route: RouteName
    cloud_min_complexity_score: int = Field(
        ge=1,
        le=5,
    )


class ComplexityPolicy(BaseModel):
    cloud_min_score: int = Field(
        ge=1,
        le=5,
    )


class SignalRule(BaseModel):
    preferred_route: RouteName


class RoutingPolicy(BaseModel):
    """
    Validated configuration used by the routing engine.
    """

    version: int

    default_route: RouteName

    task_rules: dict[
        str,
        TaskRule,
    ]

    reasoning: ReasoningPolicy

    complexity: ComplexityPolicy

    signal_rules: dict[
        str,
        SignalRule,
    ]


POLICY_FILE = (
    Path(__file__).resolve().parent
    / "routing_policy.yaml"
)


@lru_cache
def load_routing_policy() -> RoutingPolicy:
    """
    Load and validate the routing policy.

    lru_cache means the YAML file is loaded once per
    application process instead of on every request.
    """

    if not POLICY_FILE.exists():
        raise FileNotFoundError(
            f"Routing policy not found: {POLICY_FILE}"
        )

    with POLICY_FILE.open(
        "r",
        encoding="utf-8",
    ) as file:
        raw_policy = yaml.safe_load(file)

    if not isinstance(
        raw_policy,
        dict,
    ):
        raise ValueError(
            "Routing policy must contain a YAML object."
        )

    return RoutingPolicy.model_validate(
        raw_policy
    )


if __name__ == "__main__":

    policy = load_routing_policy()

    print("\nROUTING POLICY")
    print("=" * 60)

    print(
        "Version:",
        policy.version,
    )

    print(
        "Default route:",
        policy.default_route,
    )

    print(
        "Structured output:",
        policy.task_rules[
            "STRUCTURED_OUTPUT"
        ].preferred_route,
    )

    print(
        "Reasoning cloud threshold:",
        policy.reasoning.cloud_min_complexity_score,
    )

    print(
        "High complexity threshold:",
        policy.complexity.cloud_min_score,
    )

    print(
        "Multi-step numeric reasoning:",
        policy.signal_rules[
            "multi_step_numeric_reasoning"
        ].preferred_route,
    )