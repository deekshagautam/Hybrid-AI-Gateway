import secrets

from fastapi import (
    Header,
    HTTPException,
    status,
)

from config.settings import get_settings


# ---------------------------------------------------------
# Centralized configuration
# ---------------------------------------------------------

settings = get_settings()

GATEWAY_API_KEY = (
    settings.gateway_api_key.get_secret_value()
    if settings.gateway_api_key
    else None
)


# ---------------------------------------------------------
# Authentication
# ---------------------------------------------------------

def verify_api_key(
    x_api_key: str | None = Header(
        default=None,
        alias="X-API-Key",
    ),
) -> None:
    """
    Verify the API key supplied by the client.

    The expected gateway API key is loaded through the
    centralized settings module.

    Secret values are never returned in error messages.
    """

    # -----------------------------------------------------
    # Server authentication is not configured
    # -----------------------------------------------------

    if not GATEWAY_API_KEY:

        raise HTTPException(
            status_code=(
                status.HTTP_503_SERVICE_UNAVAILABLE
            ),
            detail=(
                "Gateway authentication "
                "is not configured."
            ),
        )

    # -----------------------------------------------------
    # Client did not provide an API key
    # -----------------------------------------------------

    if not x_api_key:

        raise HTTPException(
            status_code=(
                status.HTTP_401_UNAUTHORIZED
            ),
            detail="API key required.",
        )

    # -----------------------------------------------------
    # Invalid API key
    #
    # compare_digest performs a constant-time comparison,
    # which avoids leaking information through timing.
    # -----------------------------------------------------

    if not secrets.compare_digest(
        x_api_key,
        GATEWAY_API_KEY,
    ):

        raise HTTPException(
            status_code=(
                status.HTTP_401_UNAUTHORIZED
            ),
            detail="Invalid API key.",
        )