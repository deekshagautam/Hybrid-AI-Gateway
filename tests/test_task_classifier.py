from routing.task_classifier import classify_task


def test_extraction():
    result = classify_task(
        "Extract the invoice number from this text."
    )

    assert result["task_type"] == "EXTRACTION"


def test_structured_output():
    result = classify_task(
        "Return the customer details as valid JSON."
    )

    assert result["task_type"] == "STRUCTURED_OUTPUT"


def test_summarization():
    result = classify_task(
        "Summarize this report in three bullet points."
    )

    assert result["task_type"] == "SUMMARIZATION"


def test_calculation():
    result = classify_task(
        "Calculate 18% of 4500."
    )

    assert result["task_type"] == "CALCULATION"


def test_reasoning_compare():
    result = classify_task(
        "Compare these two policies and decide which is better."
    )

    assert result["task_type"] == "REASONING"


def test_reasoning_conditional():
    result = classify_task(
        "If the security scan fails, then should deployment continue?"
    )

    assert result["task_type"] == "REASONING"


def test_grounded_qa():
    result = classify_task(
        """
        Based on the following document,
        who approved the deployment?
        """
    )

    assert result["task_type"] == "GROUNDED_QA"


def test_general():
    result = classify_task(
        "Explain what an API is."
    )

    assert result["task_type"] == "GENERAL"


def test_json_takes_priority_over_extraction():
    result = classify_task(
        """
        Extract the customer name and order ID
        and return the result as valid JSON.
        """
    )

    assert result["task_type"] == "STRUCTURED_OUTPUT"


def test_summary_takes_priority_over_reasoning_word():
    result = classify_task(
        "Summarize why the deployment failed."
    )

    assert result["task_type"] == "SUMMARIZATION"