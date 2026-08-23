import time

import httpx
import ollama

from config.settings import get_settings


# ---------------------------------------------------------
# Centralized configuration
# ---------------------------------------------------------

settings = get_settings()


MODEL_NAME = (
    settings.local_model_name
)

LOCAL_TIMEOUT_SECONDS = (
    settings.local_timeout_seconds
)

OLLAMA_HOST = (
    settings.ollama_host
)


# ---------------------------------------------------------
# Ollama client
# ---------------------------------------------------------

local_client = ollama.Client(
    host=OLLAMA_HOST,
    timeout=LOCAL_TIMEOUT_SECONDS,
)


# ---------------------------------------------------------
# Safe error response
# ---------------------------------------------------------

def _error_result(
    error_code: str,
    error_message: str,
) -> dict:
    """
    Build a consistent and safe local-model
    failure response.

    Raw exceptions are intentionally not exposed.
    """

    return {
        "success": False,

        "model": MODEL_NAME,

        "execution": "LOCAL",

        "response": None,

        "error": error_message,

        "error_code": error_code,

        "total_time_seconds": None,

        "input_tokens": None,

        "output_tokens": None,

        "tokens_per_second": None,
    }


# ---------------------------------------------------------
# Local model generation
# ---------------------------------------------------------

def generate_local(
    prompt: str,
) -> dict:
    """
    Generate a response using the local Gemma model
    through Ollama.

    The Ollama host and timeout are controlled by
    config/settings.py.

    Prompt data stays within the configured Ollama
    environment and is never sent to Groq here.
    """

    start_time = (
        time.perf_counter()
    )

    try:

        response = (
            local_client.generate(
                model=MODEL_NAME,

                prompt=prompt,

                options={
                    "temperature": 0,
                },
            )
        )

    # -----------------------------------------------------
    # Timeout
    # -----------------------------------------------------

    except httpx.TimeoutException:

        return _error_result(
            error_code="LOCAL_TIMEOUT",

            error_message=(
                "Local model request timed out."
            ),
        )

    # -----------------------------------------------------
    # Ollama unavailable
    # -----------------------------------------------------

    except ConnectionError:

        return _error_result(
            error_code=(
                "LOCAL_UNAVAILABLE"
            ),

            error_message=(
                "Local model service is unavailable."
            ),
        )

    # -----------------------------------------------------
    # Ollama/model response error
    # -----------------------------------------------------

    except ollama.ResponseError:

        return _error_result(
            error_code=(
                "LOCAL_MODEL_ERROR"
            ),

            error_message=(
                "Local model could not "
                "process the request."
            ),
        )

    # -----------------------------------------------------
    # Unexpected failure
    # -----------------------------------------------------

    except Exception:

        return _error_result(
            error_code="LOCAL_ERROR",

            error_message=(
                "Unexpected local model failure."
            ),
        )

    # -----------------------------------------------------
    # Successful response
    # -----------------------------------------------------

    end_time = (
        time.perf_counter()
    )

    total_time = (
        end_time
        - start_time
    )

    input_tokens = (
        getattr(
            response,
            "prompt_eval_count",
            0,
        )
        or 0
    )

    output_tokens = (
        getattr(
            response,
            "eval_count",
            0,
        )
        or 0
    )

    eval_duration_ns = (
        getattr(
            response,
            "eval_duration",
            0,
        )
        or 0
    )

    eval_duration_seconds = (
        eval_duration_ns
        / 1_000_000_000
        if eval_duration_ns
        else 0
    )

    tokens_per_second = (
        output_tokens
        / eval_duration_seconds
        if eval_duration_seconds > 0
        else 0
    )

    response_text = (
        getattr(
            response,
            "response",
            "",
        )
        or ""
    )

    return {
        "success": True,

        "model": MODEL_NAME,

        "execution": "LOCAL",

        "response": (
            response_text.strip()
        ),

        "error": None,

        "error_code": None,

        "total_time_seconds": round(
            total_time,
            4,
        ),

        "input_tokens": (
            input_tokens
        ),

        "output_tokens": (
            output_tokens
        ),

        "tokens_per_second": round(
            tokens_per_second,
            2,
        ),
    }


# ---------------------------------------------------------
# Manual test
# ---------------------------------------------------------

if __name__ == "__main__":

    result = generate_local(
        (
            "Explain what an API is "
            "in one short sentence."
        )
    )

    print(
        "\nLOCAL MODEL RESULT"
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
        "Ollama host:",
        OLLAMA_HOST,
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
        result[
            "total_time_seconds"
        ],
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
        result[
            "tokens_per_second"
        ],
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