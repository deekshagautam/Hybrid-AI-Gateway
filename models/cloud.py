import os
import time

from dotenv import load_dotenv
from groq import Groq


# ---------------------------------------------------------
# Configuration
# ---------------------------------------------------------

# override=True makes sure this project's .env value
# is used even if an older GROQ_API_KEY exists in the shell.
load_dotenv(override=True)

MODEL_NAME = "openai/gpt-oss-120b"


def generate_cloud(prompt: str) -> dict:
    """
    Send a prompt to GPT-OSS 120B through GroqCloud.

    Only requests explicitly allowed by the privacy/router
    policy should ever reach this function.
    """

    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        return {
            "success": False,
            "model": MODEL_NAME,
            "execution": "CLOUD",
            "response": None,
            "error": "GROQ_API_KEY is not configured.",
            "total_time_seconds": None,
            "input_tokens": None,
            "output_tokens": None,
            "tokens_per_second": None,
        }

    client = Groq(
        api_key=api_key
    )

    start_time = time.perf_counter()

    try:
        completion = client.chat.completions.create(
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

    except Exception as error:
        return {
            "success": False,
            "model": MODEL_NAME,
            "execution": "CLOUD",
            "response": None,
            "error": str(error),
            "total_time_seconds": None,
            "input_tokens": None,
            "output_tokens": None,
            "tokens_per_second": None,
        }

    end_time = time.perf_counter()

    total_time = end_time - start_time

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
    )

    return {
        "success": True,
        "model": MODEL_NAME,
        "execution": "CLOUD",
        "response": response_text.strip(),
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

    result = generate_cloud(
        test_prompt
    )

    print("\nCLOUD MODEL RESULT")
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