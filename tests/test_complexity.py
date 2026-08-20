from routing.complexity import estimate_complexity


def test_simple_general_question():

    result = estimate_complexity(
        "Explain what an API is."
    )

    assert result["complexity_score"] == 1
    assert result["complexity_level"] == "LOW"


def test_simple_extraction():

    result = estimate_complexity(
        "Extract the invoice number from this text."
    )

    assert result["complexity_level"] == "LOW"


def test_simple_calculation():

    result = estimate_complexity(
        "Calculate 18% of 4500."
    )

    assert result["complexity_level"] == "LOW"


def test_reasoning_request():

    result = estimate_complexity(
        """
        Compare these two policies and determine
        which one is more appropriate.
        """
    )

    assert (
        "reasoning_required"
        in result["signals"]
    )

    assert result["complexity_score"] >= 2


def test_multi_step_request():

    result = estimate_complexity(
        """
        First read the request.
        Then check the policy.
        After that determine the approval level.
        Finally return the result.
        """
    )

    assert (
        "multi_step"
        in result["signals"]
    )

    assert result["complexity_score"] >= 2


def test_multiple_constraints():

    result = estimate_complexity(
        """
        The transaction must be approved.
        If the amount exceeds 25000,
        manager approval is required.
        The user cannot proceed unless
        the security scan passes.
        """
    )

    assert (
        "multiple_constraints"
        in result["signals"]
    )


def test_multi_step_numeric_reasoning():

    result = estimate_complexity(
        """
        A store starts with 200 units.

        First it sells 25 percent of them.
        Then 30 new units arrive.
        Finally one third of the current
        stock is shipped.

        How many units remain?
        """
    )

    assert (
        "multi_step_numeric_reasoning"
        in result["signals"]
    )

    assert result["complexity_level"] in [
        "MEDIUM",
        "HIGH",
    ]


def test_complex_request():

    result = estimate_complexity(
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
        """
    )

    assert result["complexity_score"] >= 4
    assert result["complexity_level"] == "HIGH"


def test_score_never_exceeds_five():

    request = """
    Compare and analyze several alternatives.

    First evaluate the first policy.
    Then evaluate the second policy.
    After that compare the results.

    If condition A applies, use rule one.
    If condition B applies, use rule two.
    The result must satisfy all constraints.

    Calculate percentages, ratios and totals.

    Why is option A better?
    Why is option B worse?
    Which option should be selected?
    """

    result = estimate_complexity(
        request
    )

    assert result["complexity_score"] <= 5