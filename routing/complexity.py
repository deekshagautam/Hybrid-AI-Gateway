import re


COMPLEXITY_LOW = "LOW"
COMPLEXITY_MEDIUM = "MEDIUM"
COMPLEXITY_HIGH = "HIGH"


def estimate_complexity(text: str) -> dict:
    """
    Estimate how difficult a request appears.

    This runs completely locally and does not call an LLM.

    Score:
        1 = very simple
        2 = simple
        3 = medium
        4 = complex
        5 = very complex
    """

    text_lower = text.lower()
    words = text.split()

    score = 1
    reasons = []
    signals = []

    # -----------------------------------------------------
    # 1. Prompt length
    # -----------------------------------------------------

    word_count = len(words)

    if word_count > 60:
        score += 1

        signals.append("long_prompt")

        reasons.append(
            f"Prompt contains {word_count} words."
        )

    if word_count > 180:
        score += 1

        signals.append("very_long_prompt")

        reasons.append(
            "Prompt contains a large amount of context."
        )

    # -----------------------------------------------------
    # 2. Multi-step instructions
    # -----------------------------------------------------

    step_patterns = [
        r"\bfirst\b",
        r"\bsecond\b",
        r"\bthird\b",
        r"\bthen\b",
        r"\bafter\b",
        r"\bbefore\b",
        r"\bfinally\b",
        r"\bnext\b",
    ]

    step_count = sum(
        len(re.findall(pattern, text_lower))
        for pattern in step_patterns
    )

    if step_count >= 2:
        score += 1

        signals.append("multi_step")

        reasons.append(
            "Multiple sequential steps detected."
        )

    # -----------------------------------------------------
    # 3. Reasoning / comparison
    # -----------------------------------------------------

    reasoning_patterns = [
        r"\bcompare\b",
        r"\banalyze\b",
        r"\banalyse\b",
        r"\bdetermine\b",
        r"\bdecide\b",
        r"\bevaluate\b",
        r"\btrade[- ]?off\b",
        r"\bwhy\b",
        r"\bjustify\b",
    ]

    reasoning_count = sum(
        len(re.findall(pattern, text_lower))
        for pattern in reasoning_patterns
    )

    if reasoning_count >= 1:
        score += 1

        signals.append("reasoning_required")

        reasons.append(
            "Reasoning or comparison appears to be required."
        )

    # -----------------------------------------------------
    # 4. Conditional / constraint reasoning
    # -----------------------------------------------------

    constraint_patterns = [
        r"\bif\b",
        r"\bunless\b",
        r"\bonly if\b",
        r"\bmust\b",
        r"\bcannot\b",
        r"\bshould not\b",
        r"\bat least\b",
        r"\bat most\b",
        r"\bexactly\b",
    ]

    constraint_count = sum(
        len(re.findall(pattern, text_lower))
        for pattern in constraint_patterns
    )

    if constraint_count >= 2:
        score += 1

        signals.append("multiple_constraints")

        reasons.append(
            "Multiple conditions or constraints detected."
        )

    # A larger number of interacting constraints
    # increases complexity further.

    if constraint_count >= 4:
        score += 1

        signals.append("many_constraints")

        reasons.append(
            "A large number of interacting constraints detected."
        )

    # -----------------------------------------------------
    # 5. Multi-step numerical reasoning
    # -----------------------------------------------------

    numbers = re.findall(
        r"\b\d+(?:\.\d+)?%?\b",
        text_lower,
    )

    arithmetic_terms = [
        "percent",
        "percentage",
        "%",
        "discount",
        "tax",
        "ratio",
        "increase",
        "decrease",
        "remaining",
        "half",
        "third",
        "quarter",
        "total",
    ]

    arithmetic_signal_count = sum(
        1
        for term in arithmetic_terms
        if term in text_lower
    )

    if (
        len(numbers) >= 3
        and arithmetic_signal_count >= 2
    ):
        score += 1

        signals.append(
            "multi_step_numeric_reasoning"
        )

        reasons.append(
            "Several numerical values and operations detected."
        )

    # -----------------------------------------------------
    # 6. Multiple questions
    # -----------------------------------------------------

    question_count = text.count("?")

    if question_count >= 3:
        score += 1

        signals.append("multiple_questions")

        reasons.append(
            "Multiple questions must be answered."
        )

    # -----------------------------------------------------
    # Keep score within 1-5
    # -----------------------------------------------------

    score = min(score, 5)

    # -----------------------------------------------------
    # Convert score into level
    # -----------------------------------------------------

    if score <= 2:
        level = COMPLEXITY_LOW

    elif score == 3:
        level = COMPLEXITY_MEDIUM

    else:
        level = COMPLEXITY_HIGH

    # -----------------------------------------------------
    # Simple requests may trigger no special signals
    # -----------------------------------------------------

    if not reasons:
        reasons.append(
            "No significant complexity signals detected."
        )

    return {
        "complexity_score": score,
        "complexity_level": level,
        "signals": signals,
        "reasons": reasons,
        "word_count": word_count,
        "step_count": step_count,
        "constraint_count": constraint_count,
    }


# ---------------------------------------------------------
# Manual test
# ---------------------------------------------------------

if __name__ == "__main__":

    examples = [
        "Explain what an API is.",

        "Extract the invoice number from this text.",

        "Calculate 18% of 4500.",

        """
        Compare these two policies and determine
        which one is more suitable.
        """,

        """
        A store has 200 units.
        First it sells 25 percent of them.
        Then 30 new units arrive.
        Finally one third of the current stock is shipped.
        How many units remain?
        """,

        """
        Compare four company policies.

        If a customer is premium,
        Policy A may apply.

        If the transaction exceeds 25000,
        Manager approval is required.

        The transaction must pass the
        security check and cannot proceed
        unless the account is active.

        Determine which policy applies,
        calculate the correct approval level,
        and justify your decision.
        """,
    ]

    for request in examples:

        result = estimate_complexity(
            request
        )

        print("\nRequest:")
        print(request.strip())

        print(
            "Score:",
            result["complexity_score"],
        )

        print(
            "Level:",
            result["complexity_level"],
        )

        print(
            "Signals:",
            result["signals"],
        )

        print(
            "Reasons:",
            result["reasons"],
        )

        print(
            "Word count:",
            result["word_count"],
        )

        print(
            "Step count:",
            result["step_count"],
        )

        print(
            "Constraint count:",
            result["constraint_count"],
        )