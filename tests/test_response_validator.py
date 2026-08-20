from validation.response_validator import validate_response


def test_general_non_empty_response_passes():
    result = validate_response(
        response="An API allows systems to communicate.",
        task_type="GENERAL",
    )

    assert result["valid"] is True
    assert result["non_empty"] is True


def test_empty_response_fails():
    result = validate_response(
        response="",
        task_type="GENERAL",
    )

    assert result["valid"] is False
    assert result["non_empty"] is False


def test_none_response_fails():
    result = validate_response(
        response=None,
        task_type="GENERAL",
    )

    assert result["valid"] is False
    assert result["non_empty"] is False


def test_raw_json_passes():
    result = validate_response(
        response='{"names": ["Alice", "Bob"]}',
        task_type="STRUCTURED_OUTPUT",
    )

    assert result["valid"] is True
    assert result["strict_json_valid"] is True
    assert result["recoverable_json"] is True


def test_json_array_passes():
    result = validate_response(
        response='["Alice", "Bob"]',
        task_type="STRUCTURED_OUTPUT",
    )

    assert result["valid"] is True
    assert result["strict_json_valid"] is True


def test_markdown_json_is_recoverable_but_not_strict():
    result = validate_response(
        response="""```json
{
  "names": ["Alice", "Bob"]
}
```""",
        task_type="STRUCTURED_OUTPUT",
    )

    assert result["valid"] is False
    assert result["strict_json_valid"] is False
    assert result["recoverable_json"] is True

    assert (
        result["normalized_response"]
        == '{\n  "names": ["Alice", "Bob"]\n}'
    )


def test_plain_code_fence_is_recoverable():
    result = validate_response(
        response="""```
{"name": "Alice"}
```""",
        task_type="STRUCTURED_OUTPUT",
    )

    assert result["valid"] is False
    assert result["recoverable_json"] is True


def test_invalid_json_fails():
    result = validate_response(
        response='{"name": Alice}',
        task_type="STRUCTURED_OUTPUT",
    )

    assert result["valid"] is False
    assert result["strict_json_valid"] is False
    assert result["recoverable_json"] is False


def test_prose_before_json_fails():
    result = validate_response(
        response='Here is the result: {"name": "Alice"}',
        task_type="STRUCTURED_OUTPUT",
    )

    assert result["valid"] is False
    assert result["strict_json_valid"] is False
    assert result["recoverable_json"] is False