from typing import Literal

from pydantic import BaseModel, Field

from config.settings import get_settings


# ---------------------------------------------------------
# Centralized configuration
# ---------------------------------------------------------

settings = get_settings()

MAX_PROMPT_CHARS = (
    settings.max_prompt_chars
)


# ---------------------------------------------------------
# Shared API types
# ---------------------------------------------------------

DataClassification = Literal[
    "PUBLIC",
    "INTERNAL",
    "CONFIDENTIAL",
    "RESTRICTED",
]


# ---------------------------------------------------------
# Request schema
# ---------------------------------------------------------

class ChatRequest(BaseModel):
    """
    Request accepted by the Hybrid AI Gateway.
    """

    prompt: str = Field(
        ...,
        min_length=1,
        max_length=MAX_PROMPT_CHARS,
        description=(
            "Prompt to process through the AI gateway."
        ),
    )

    data_classification: DataClassification | None = Field(
        default=None,
        description=(
            "Optional caller-declared data classification. "
            "The gateway may increase this classification "
            "if more sensitive data is detected, but it "
            "will never downgrade detected sensitive data."
        ),
    )


# ---------------------------------------------------------
# Response schema
# ---------------------------------------------------------

class ChatResponse(BaseModel):
    """
    Public API response returned by the Hybrid AI Gateway.
    """

    success: bool

    response: str | None

    privacy_level: str
    cloud_allowed: bool

    task_type: str

    complexity_score: int
    complexity_level: str

    initial_route: Literal[
        "LOCAL",
        "CLOUD",
    ]

    final_route: str

    model: str | None
    execution: str | None

    fallback_used: bool

    latency_seconds: float | None

    validation_passed: bool | None

    routing_reasons: list[str]

    error: str | None