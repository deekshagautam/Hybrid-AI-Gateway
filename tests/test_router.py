from routing.router import route_request


def test_simple_public_request_routes_local():
    result = route_request(
        "Explain what an API is."
    )

    assert result["route"] == "LOCAL"
    assert result["privacy"]["cloud_allowed"] is True


def test_simple_extraction_routes_local():
    result = route_request(
        "Extract the invoice number from this text."
    )

    assert result["route"] == "LOCAL"
    assert result["task"]["task_type"] == "EXTRACTION"


def test_structured_output_routes_cloud():
    result = route_request(
        "Return the customer details as valid JSON."
    )

    assert result["route"] == "CLOUD"
    assert result["task"]["task_type"] == "STRUCTURED_OUTPUT"


def test_multi_step_numeric_reasoning_routes_cloud():
    result = route_request(
        """
        A store has 200 units.
        First it sells 25 percent.
        Then 30 new units arrive.
        Finally one third of the current stock is shipped.
        How many units remain?
        """
    )

    assert result["route"] == "CLOUD"

    assert (
        "multi_step_numeric_reasoning"
        in result["complexity"]["signals"]
    )


def test_confidential_request_never_routes_cloud():
    result = route_request(
        """
        Customer ID: CUST-9281.
        Compare the available account options
        and determine which one is best.
        """
    )

    assert result["privacy"]["privacy_level"] == "CONFIDENTIAL"
    assert result["privacy"]["cloud_allowed"] is False
    assert result["route"] == "LOCAL"


def test_restricted_request_never_routes_cloud():
    result = route_request(
        """
        API key: gsk_exampleSecretKey123456

        Analyze why this API call is failing.
        """
    )

    assert result["privacy"]["privacy_level"] == "RESTRICTED"
    assert result["privacy"]["cloud_allowed"] is False
    assert result["route"] == "LOCAL"


def test_confidential_structured_output_still_routes_local():
    result = route_request(
        """
        Customer ID: CUST-9281
        Email: customer@example.com

        Return the customer details as valid JSON.
        """
    )

    # Normally structured output prefers cloud.
    assert result["task"]["task_type"] == "STRUCTURED_OUTPUT"

    # But privacy must override that preference.
    assert result["privacy"]["cloud_allowed"] is False
    assert result["route"] == "LOCAL"


def test_restricted_complex_reasoning_still_routes_local():
    result = route_request(
        """
        Password: MySecretPassword123

        Compare four authentication approaches.

        If option A fails, evaluate option B.
        If option B fails, evaluate option C.
        The solution must meet security requirements
        and cannot expose credentials.

        Determine the best approach and justify it.
        """
    )

    assert result["privacy"]["privacy_level"] == "RESTRICTED"
    assert result["privacy"]["cloud_allowed"] is False

    # Complexity can be high, but privacy wins.
    assert result["route"] == "LOCAL"


def test_router_returns_explanation():
    result = route_request(
        "Explain what an API is."
    )

    assert "reasons" in result
    assert len(result["reasons"]) > 0


def test_router_returns_all_analysis_components():
    result = route_request(
        "Explain what an API is."
    )

    assert "privacy" in result
    assert "task" in result
    assert "complexity" in result
    assert "route" in result
    assert "reasons" in result