from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from config.settings import get_settings


# ---------------------------------------------------------
# Centralized configuration
# ---------------------------------------------------------

settings = get_settings()

MAX_REQUEST_BODY_BYTES = (
    settings.max_request_body_bytes
)


# ---------------------------------------------------------
# Request-size middleware
# ---------------------------------------------------------

class RequestSizeLimitMiddleware(
    BaseHTTPMiddleware
):
    """
    Reject HTTP request bodies that exceed the configured
    maximum size.

    The limit is loaded from the centralized settings
    module instead of being hard-coded here.
    """

    async def dispatch(
        self,
        request: Request,
        call_next,
    ):
        # -------------------------------------------------
        # 1. Fast check using Content-Length
        # -------------------------------------------------

        content_length = request.headers.get(
            "content-length"
        )

        if content_length:

            try:
                content_length_value = int(
                    content_length
                )

            except ValueError:
                return JSONResponse(
                    status_code=400,
                    content={
                        "detail": (
                            "Invalid Content-Length header."
                        )
                    },
                )

            if (
                content_length_value
                > MAX_REQUEST_BODY_BYTES
            ):
                return JSONResponse(
                    status_code=413,
                    content={
                        "detail": (
                            "Request body is too large."
                        )
                    },
                )

        # -------------------------------------------------
        # 2. Verify actual request body size
        #
        # This also protects against requests where the
        # Content-Length header is absent or incorrect.
        # -------------------------------------------------

        body = await request.body()

        if (
            len(body)
            > MAX_REQUEST_BODY_BYTES
        ):
            return JSONResponse(
                status_code=413,
                content={
                    "detail": (
                        "Request body is too large."
                    )
                },
            )

        # -------------------------------------------------
        # 3. Continue request processing
        # -------------------------------------------------

        return await call_next(
            request
        )