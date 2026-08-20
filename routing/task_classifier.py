import re


TASK_EXTRACTION = "EXTRACTION"
TASK_GROUNDED_QA = "GROUNDED_QA"
TASK_SUMMARIZATION = "SUMMARIZATION"
TASK_CALCULATION = "CALCULATION"
TASK_REASONING = "REASONING"
TASK_STRUCTURED_OUTPUT = "STRUCTURED_OUTPUT"
TASK_GENERAL = "GENERAL"


def classify_task(text: str) -> dict:
    """
    Classify the user's request into a broad task category.

    This runs locally and does not call any LLM.
    """

    text_lower = text.lower()

    # -----------------------------------------------------
    # Structured output
    # -----------------------------------------------------

    structured_patterns = [
        r"\bjson\b",
        r"\bschema\b",
        r"\bstructured output\b",
        r"\breturn only\b",
        r"\bvalid json\b",
    ]

    if any(
        re.search(pattern, text_lower)
        for pattern in structured_patterns
    ):
        return {
            "task_type": TASK_STRUCTURED_OUTPUT,
            "reason": "Structured or machine-readable output requested.",
        }

    # -----------------------------------------------------
    # Extraction
    # -----------------------------------------------------

    extraction_patterns = [
        r"\bextract\b",
        r"\bfind the\b",
        r"\bidentify\b",
        r"\bpull out\b",
        r"\bget the .* from\b",
    ]

    if any(
        re.search(pattern, text_lower)
        for pattern in extraction_patterns
    ):
        return {
            "task_type": TASK_EXTRACTION,
            "reason": "Information extraction request detected.",
        }

    # -----------------------------------------------------
    # Summarization
    # -----------------------------------------------------

    summarization_patterns = [
        r"\bsummarize\b",
        r"\bsummarise\b",
        r"\bsummary\b",
        r"\bshorten\b",
        r"\bbrief overview\b",
    ]

    if any(
        re.search(pattern, text_lower)
        for pattern in summarization_patterns
    ):
        return {
            "task_type": TASK_SUMMARIZATION,
            "reason": "Summarization request detected.",
        }

    # -----------------------------------------------------
    # Calculation
    # -----------------------------------------------------

    calculation_patterns = [
        r"\bcalculate\b",
        r"\bcompute\b",
        r"\bwhat is \d",
        r"\bpercentage\b",
        r"\bpercent\b",
        r"\bhow much is\b",
    ]

    if any(
        re.search(pattern, text_lower)
        for pattern in calculation_patterns
    ):
        return {
            "task_type": TASK_CALCULATION,
            "reason": "Numerical calculation request detected.",
        }

    # -----------------------------------------------------
    # Reasoning
    # -----------------------------------------------------

    reasoning_patterns = [
        r"\bwhy\b",
        r"\breason\b",
        r"\bcompare\b",
        r"\bdecide\b",
        r"\bdetermine\b",
        r"\bwhich option\b",
        r"\bif .* then\b",
        r"\banalyze\b",
        r"\banalyse\b",
    ]

    if any(
        re.search(pattern, text_lower)
        for pattern in reasoning_patterns
    ):
        return {
            "task_type": TASK_REASONING,
            "reason": "Reasoning or decision-making request detected.",
        }

    # -----------------------------------------------------
    # Grounded QA
    # -----------------------------------------------------

    grounded_patterns = [
        r"\bbased on the following\b",
        r"\busing only\b",
        r"\baccording to the document\b",
        r"\baccording to the text\b",
        r"\bfrom the source\b",
        r"\bgiven this context\b",
    ]

    if any(
        re.search(pattern, text_lower)
        for pattern in grounded_patterns
    ):
        return {
            "task_type": TASK_GROUNDED_QA,
            "reason": "Question grounded in supplied context detected.",
        }

    # -----------------------------------------------------
    # General fallback
    # -----------------------------------------------------

    return {
        "task_type": TASK_GENERAL,
        "reason": "No specialized task pattern detected.",
    }


if __name__ == "__main__":

    examples = [
        "Extract the invoice number from this text.",
        "Summarize this report in three bullets.",
        "Calculate 18% of 4500.",
        "Compare these two policies and decide which is better.",
        "Return the customer details as valid JSON.",
        "Explain what an API is.",
    ]

    for request in examples:

        result = classify_task(request)

        print("\nRequest:")
        print(request)

        print("Task type:", result["task_type"])
        print("Reason:", result["reason"])