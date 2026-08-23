import time

import groq
from groq import Groq

from config.settings import get_settings


# ---------------------------------------------------------
# Centralized configuration
# ---------------------------------------------------------

settings = get_settings()


MODEL_NAME = (
    settings.cloud_model_name
)

CLOUD_TIMEOUT_SECONDS = (
    settings.cloud_timeout_seconds
)

CLOUD_MAX_RETRIES = (
    settings.cloud_max_retries
)

GROQ_API_KEY = (
    settings.groq_api_key.get_secret_value()
    if settings.groq_api_key
    else None
)


# ---------------------------------------------------------
# Groq client
# ---------------------------------------------------------

# Create one reusable client for the application process.
#
# If no Groq key is configured, we keep the client as None
# and generate_cloud() returns a controlled error instead
# of crashing during import.

cloud_client = (
    Groq(
        api_key=GROQ_API_KEY,
        timeout=CLOUD_TIMEOUT_SECONDS,
        max_retries=CLOUD_MAX_RETRIES,
    )
    if GROQ_API_KEY
    else None
)


# ---------------------------------------------------------
# Safe error response
# ---------------------------------------------------------

def _error_result(
    error_code: str,
    error_message: str,
) -> dict:
    """
    Build a predictable cloud-provider error response.

    Raw Groq exceptions are intentionally not returned
    because they may contain implementation details.
    """

    return {
        "success": False,
        "model": MODEL_NAME,
        "execution": "CLOUD",
        "response": None,
        "error": error_message,
        "error_code": error_code,
        "total_time_seconds": None,
        "input_tokens": None,
        "output_tokens": None,
        "tokens_per_second": None,
    }


# ---------------------------------------------------------
# Cloud generation
# ---------------------------------------------------------

def generate_cloud(
    prompt: str,
) -> dict:
    """
    Generate a response using GPT-OSS 120B through Groq.

    IMPORTANT:
    This function itself does not make privacy decisions.

    The gateway/router must verify that cloud processing
    is permitted before calling generate_cloud().
    """

    # -----------------------------------------------------
    # 1. Cloud configuration check
    # -----------------------------------------------------

    if cloud_client is None:

        return _error_result(
            error_code=(
                "CLOUD_NOT_CONFIGURED"
            ),
            error_message=(
                "Cloud model is not configured."
            ),
        )

    start_time = time.perf_counter()

    # -----------------------------------------------------
    # 2. Provider call
    # -----------------------------------------------------

    try:

        completion = (
            cloud_client
            .chat
            .completions
            .create(
                model=MODEL_NAME,

                messages=[
                    {
                        "role": "user",
                        "content": prompt,
                    }
                ],

                temperature=0,

                max_completion_tokens=256,

                reasoning_effort="low",

                reasoning_format="hidden",
            )
        )

    # -----------------------------------------------------
    # 3. Timeout
    # -----------------------------------------------------

    except groq.APITimeoutError:

        return _error_result(
            error_code="CLOUD_TIMEOUT",
            error_message=(
                "Cloud model request timed out."
            ),
        )

    # -----------------------------------------------------
    # 4. Network / provider unavailable
    # -----------------------------------------------------

    except groq.APIConnectionError:

        return _error_result(
            error_code=(
                "CLOUD_UNAVAILABLE"
            ),
            error_message=(
                "Cloud model service is unavailable."
            ),
        )

    # -----------------------------------------------------
    # 5. Rate limiting
    # -----------------------------------------------------

    except groq.RateLimitError:

        return _error_result(
            error_code=(
                "CLOUD_RATE_LIMITED"
            ),
            error_message=(
                "Cloud model rate limit reached."
            ),
        )

    # -----------------------------------------------------
    # 6. Authentication problem
    # -----------------------------------------------------

    except groq.AuthenticationError:

        return _error_result(
            error_code=(
                "CLOUD_AUTH_ERROR"
            ),
            error_message=(
                "Cloud model authentication failed."
            ),
        )

    # -----------------------------------------------------
    # 7. Other provider/API errors
    # -----------------------------------------------------

    except groq.APIStatusError:

        return _error_result(
            error_code=(
                "CLOUD_PROVIDER_ERROR"
            ),
            error_message=(
                "Cloud provider could not "
                "process the request."
            ),
        )

    # -----------------------------------------------------
    # 8. Unexpected error
    # -----------------------------------------------------

    except Exception:

        return _error_result(
            error_code="CLOUD_ERROR",
            error_message=(
                "Unexpected cloud model failure."
            ),
        )

    # -----------------------------------------------------
    # 9. Successful response
    # -----------------------------------------------------

    end_time = time.perf_counter()

    total_time = (
        end_time - start_time
    )

    usage = completion.usage

    input_tokens = (
        usage.prompt_tokens
        if usage
        else 0
    )

    output_tokens = (
        usage.completion_tokens
        if usage
        else 0
    )

    # Groq may provide provider-side completion time.
    completion_time = (
        getattr(
            usage,
            "completion_time",
            0,
        )
        if usage
        else 0
    )

    tokens_per_second = (
        output_tokens / completion_time
        if completion_time
        else 0
    )

    response_text = (
        completion
        .choices[0]
        .message
        .content
        or ""
    )

    return {
        "success": True,

        "model": MODEL_NAME,

        "execution": "CLOUD",

        "response": (
            response_text.strip()
        ),

        "error": None,

        "error_code": None,

        "total_time_seconds": round(
            total_time,
            4,
        ),

        "input_tokens": input_tokens,

        "output_tokens": output_tokens,

        "tokens_per_second": round(
            tokens_per_second,
            2,
        ),
    }


# ---------------------------------------------------------
# Manual test
# ---------------------------------------------------------

if __name__ == "__main__":

    result = generate_cloud(
        "Explain what an API is in one short sentence."
    )

    print(
        "\nCLOUD MODEL RESULT"
    )

    print(
        "=" * 60
    )

    print(
        "Success:",
        result["success"],
    )

    print(
        "Model:",
        result["model"],
    )

    print(
        "Execution:",
        result["execution"],
    )

    print(
        "Response:",
        result["response"],
    )

    print(
        "Latency:",
        result["total_time_seconds"],
        "seconds",
    )

    print(
        "Input tokens:",
        result["input_tokens"],
    )

    print(
        "Output tokens:",
        result["output_tokens"],
    )

    print(
        "Generation speed:",
        result["tokens_per_second"],
        "tokens/sec",
    )

    print(
        "Error code:",
        result["error_code"],
    )

    print(
        "Error:",
        result["error"],
    )