import time

import ollama


MODEL_NAME = "gemma3:4b"


def generate_local(prompt: str) -> dict:
    """
    Send a prompt to the local Gemma model through Ollama.

    No prompt data leaves the local machine.
    """

    start_time = time.perf_counter()

    try:
        response = ollama.generate(
            model=MODEL_NAME,
            prompt=prompt,
            options={
                "temperature": 0
            },
        )

    except Exception as error:
        return {
            "success": False,
            "model": MODEL_NAME,
            "execution": "LOCAL",
            "response": None,
            "error": str(error),
            "total_time_seconds": None,
            "input_tokens": None,
            "output_tokens": None,
            "tokens_per_second": None,
        }

    end_time = time.perf_counter()

    total_time = end_time - start_time

    input_tokens = response.get(
        "prompt_eval_count",
        0,
    )

    output_tokens = response.get(
        "eval_count",
        0,
    )

    eval_duration_ns = response.get(
        "eval_duration",
        0,
    )

    # Ollama reports duration in nanoseconds.
    eval_duration_seconds = (
        eval_duration_ns / 1_000_000_000
        if eval_duration_ns
        else 0
    )

    tokens_per_second = (
        output_tokens / eval_duration_seconds
        if eval_duration_seconds > 0
        else 0
    )

    return {
        "success": True,
        "model": MODEL_NAME,
        "execution": "LOCAL",
        "response": response.get(
            "response",
            "",
        ).strip(),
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
        "error": None,
    }


# ---------------------------------------------------------
# Manual test
# ---------------------------------------------------------

if __name__ == "__main__":

    test_prompt = (
        "Explain what an API is in one short sentence."
    )

    result = generate_local(
        test_prompt
    )

    print("\nLOCAL MODEL RESULT")
    print("=" * 60)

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

    if result["error"]:
        print(
            "Error:",
            result["error"],
        )