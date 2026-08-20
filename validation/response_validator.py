import json
import re

from routing.task_classifier import TASK_STRUCTURED_OUTPUT


def _remove_json_fence(response: str) -> str:
    """
    Remove Markdown code fences around JSON.

    Example:

    ```json
    {"name": "Alice"}
    ```

    becomes:

    {"name": "Alice"}
    """

    text = response.strip()

    pattern = re.compile(
        r"^```(?:json)?\s*(.*?)\s*```$",
        re.IGNORECASE | re.DOTALL,
    )

    match = pattern.match(text)

    if match:
        return match.group(1).strip()

    return text


def _is_valid_json(text: str) -> bool:
    """
    Check whether a string is valid JSON.
    """

    try:
        json.loads(text)
        return True

    except (json.JSONDecodeError, TypeError):
        return False


def validate_response(
    response: str,
    task_type: str,
) -> dict:
    """
    Validate a model response based on its task type.

    V1 rules:

    1. Empty responses fail.
    2. General responses pass if non-empty.
    3. Structured-output requests must return raw valid JSON.
    4. JSON inside Markdown fences is considered recoverable,
       but does not count as strict compliance.
    """

    # -----------------------------------------------------
    # 1. Missing response
    # -----------------------------------------------------

    if response is None:

        return {
            "valid": False,
            "task_type": task_type,
            "non_empty": False,
            "strict_json_valid": None,
            "recoverable_json": None,
            "normalized_response": None,
            "reasons": [
                "Model returned no response."
            ],
        }

    stripped_response = response.strip()

    # -----------------------------------------------------
    # 2. Empty response
    # -----------------------------------------------------

    if not stripped_response:

        return {
            "valid": False,
            "task_type": task_type,
            "non_empty": False,
            "strict_json_valid": None,
            "recoverable_json": None,
            "normalized_response": "",
            "reasons": [
                "Model returned an empty response."
            ],
        }

    # -----------------------------------------------------
    # 3. Structured output validation
    # -----------------------------------------------------

    if task_type == TASK_STRUCTURED_OUTPUT:

        # First check the exact response.
        strict_json_valid = _is_valid_json(
            stripped_response
        )

        # -------------------------------------------------
        # Valid raw JSON
        # -------------------------------------------------

        if strict_json_valid:

            return {
                "valid": True,
                "task_type": task_type,
                "non_empty": True,
                "strict_json_valid": True,
                "recoverable_json": True,
                "normalized_response": stripped_response,
                "reasons": [
                    "Response is valid raw JSON."
                ],
            }

        # -------------------------------------------------
        # Try removing Markdown fences
        # -------------------------------------------------

        recovered_response = _remove_json_fence(
            stripped_response
        )

        recoverable_json = (
            recovered_response != stripped_response
            and _is_valid_json(recovered_response)
        )

        # -------------------------------------------------
        # JSON is correct, but formatting is not strict
        # -------------------------------------------------

        if recoverable_json:

            return {
                "valid": False,
                "task_type": task_type,
                "non_empty": True,
                "strict_json_valid": False,
                "recoverable_json": True,
                "normalized_response": recovered_response,
                "reasons": [
                    "JSON content is valid but wrapped in Markdown.",
                    "Strict machine-readable output requirement was not met.",
                ],
            }

        # -------------------------------------------------
        # Invalid JSON
        # -------------------------------------------------

        return {
            "valid": False,
            "task_type": task_type,
            "non_empty": True,
            "strict_json_valid": False,
            "recoverable_json": False,
            "normalized_response": stripped_response,
            "reasons": [
                "Response is not valid JSON."
            ],
        }

    # -----------------------------------------------------
    # 4. Other task types
    # -----------------------------------------------------

    return {
        "valid": True,
        "task_type": task_type,
        "non_empty": True,
        "strict_json_valid": None,
        "recoverable_json": None,
        "normalized_response": stripped_response,
        "reasons": [
            "Non-empty response received."
        ],
    }


# ---------------------------------------------------------
# Manual tests
# ---------------------------------------------------------

if __name__ == "__main__":

    examples = [
        {
            "task_type": "GENERAL",
            "response": (
                "An API allows software systems "
                "to communicate."
            ),
        },

        {
            "task_type": "STRUCTURED_OUTPUT",
            "response": '{"names": ["Alice", "Bob"]}',
        },

        {
            "task_type": "STRUCTURED_OUTPUT",
            "response": """```json
{
  "names": ["Alice", "Bob"]
}
```""",
        },

        {
            "task_type": "STRUCTURED_OUTPUT",
            "response": (
                'Here is the result: '
                '{"name": "Alice"}'
            ),
        },

        {
            "task_type": "STRUCTURED_OUTPUT",
            "response": '{"name": Alice}',
        },

        {
            "task_type": "GENERAL",
            "response": "",
        },

        {
            "task_type": "GENERAL",
            "response": None,
        },
    ]

    for example in examples:

        result = validate_response(
            response=example["response"],
            task_type=example["task_type"],
        )

        print("\n" + "=" * 60)

        print(
            "Task:",
            example["task_type"],
        )

        print(
            "Original response:",
            example["response"],
        )

        print(
            "Valid:",
            result["valid"],
        )

        print(
            "Non-empty:",
            result["non_empty"],
        )

        print(
            "Strict JSON:",
            result["strict_json_valid"],
        )

        print(
            "Recoverable JSON:",
            result["recoverable_json"],
        )

        print(
            "Normalized response:",
            result["normalized_response"],
        )

        print(
            "Reasons:",
            result["reasons"],
        )