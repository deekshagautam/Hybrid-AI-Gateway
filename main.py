from fastapi import (
    FastAPI,
    Request,
)

from fastapi.exceptions import (
    RequestValidationError,
)

from fastapi.responses import JSONResponse

from api.routes import router

from security.request_limits import (
    RequestSizeLimitMiddleware,
)


# ---------------------------------------------------------
# FastAPI application
# ---------------------------------------------------------

app = FastAPI(
    title="Hybrid AI Gateway",
    description=(
        "Privacy-aware AI gateway that dynamically "
        "routes requests between local and cloud LLMs."
    ),
    version="0.1.0",
    debug=False,
)


# ---------------------------------------------------------
# Request-size protection
# ---------------------------------------------------------

app.add_middleware(
    RequestSizeLimitMiddleware
)


# ---------------------------------------------------------
# Safe validation errors
# ---------------------------------------------------------

@app.exception_handler(
    RequestValidationError
)
async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
):
    """
    Return validation information without returning
    the original user input.

    FastAPI's normal validation response may include
    parts of the submitted input. For an AI gateway,
    we avoid echoing potentially sensitive prompts.
    """

    safe_errors = []

    for error in exc.errors():

        safe_errors.append(
            {
                "location": error.get(
                    "loc",
                    [],
                ),

                "message": error.get(
                    "msg",
                    "Invalid request.",
                ),

                "type": error.get(
                    "type",
                    "validation_error",
                ),
            }
        )

    return JSONResponse(
        status_code=422,
        content={
            "detail": "Request validation failed.",
            "errors": safe_errors,
        },
    )


# ---------------------------------------------------------
# Safe unexpected errors
# ---------------------------------------------------------

@app.exception_handler(
    Exception
)
async def unexpected_exception_handler(
    request: Request,
    exc: Exception,
):
    """
    Prevent internal implementation details, stack
    traces, secrets, or provider errors from being
    exposed through the public API.
    """

    return JSONResponse(
        status_code=500,
        content={
            "detail": (
                "An internal gateway error occurred."
            )
        },
    )


# ---------------------------------------------------------
# API routes
# ---------------------------------------------------------

app.include_router(
    router
)


# ---------------------------------------------------------
# Root endpoint
# ---------------------------------------------------------

@app.get("/")
def root() -> dict:

    return {
        "service": "Hybrid AI Gateway",
        "version": "0.1.0",
        "status": "running",
    }