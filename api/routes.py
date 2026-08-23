from fastapi import (
    APIRouter,
    Depends,
)

from api.schemas import (
    ChatRequest,
    ChatResponse,
)

from app import process_request
from security.auth import verify_api_key


router = APIRouter()


# ---------------------------------------------------------
# Health endpoint
# ---------------------------------------------------------

@router.get(
    "/health"
)
def health_check() -> dict:
    """
    Confirm that the API process is running.

    This endpoint intentionally remains public so that
    deployment and monitoring systems can check health.
    """

    return {
        "status": "healthy",
        "service": "hybrid-ai-gateway",
    }


# ---------------------------------------------------------
# Protected chat endpoint
# ---------------------------------------------------------

@router.post(
    "/v1/chat",
    response_model=ChatResponse,
    dependencies=[
        Depends(verify_api_key),
    ],
)
def chat(
    request: ChatRequest,
) -> ChatResponse:
    """
    Process a request through the Hybrid AI Gateway.

    The endpoint requires a valid X-API-Key header.

    Caller-declared data classification is passed to
    the privacy layer before any model execution.
    """

    # -----------------------------------------------------
    # Process gateway request
    # -----------------------------------------------------

    if request.data_classification is None:

        result = process_request(
            request.prompt
        )

    else:

        result = process_request(
            request.prompt,
            data_classification=(
                request.data_classification
            ),
        )

    # -----------------------------------------------------
    # Extract internal gateway results
    # -----------------------------------------------------

    routing = result[
        "routing"
    ]

    privacy = routing[
        "privacy"
    ]

    task = routing[
        "task"
    ]

    complexity = routing[
        "complexity"
    ]

    model_result = (
        result.get(
            "model_result"
        )
        or {}
    )

    validation = (
        result.get(
            "validation"
        )
        or {}
    )

    # -----------------------------------------------------
    # Build controlled public API response
    # -----------------------------------------------------

    return ChatResponse(
        success=result[
            "success"
        ],

        response=model_result.get(
            "response"
        ),

        privacy_level=privacy[
            "privacy_level"
        ],

        cloud_allowed=privacy[
            "cloud_allowed"
        ],

        task_type=task[
            "task_type"
        ],

        complexity_score=complexity[
            "complexity_score"
        ],

        complexity_level=complexity[
            "complexity_level"
        ],

        initial_route=result[
            "initial_route"
        ],

        final_route=result[
            "final_route"
        ],

        model=model_result.get(
            "model"
        ),

        execution=model_result.get(
            "execution"
        ),

        fallback_used=result[
            "fallback_used"
        ],

        latency_seconds=model_result.get(
            "total_time_seconds"
        ),

        validation_passed=validation.get(
            "valid"
        ),

        routing_reasons=routing[
            "reasons"
        ],

        error=result.get(
            "error"
        ),
    )