from routing.privacy import analyze_privacy


def test_public_request():
    result = analyze_privacy(
        "Explain what an API is."
    )

    assert result["privacy_level"] == "PUBLIC"
    assert result["cloud_allowed"] is True
    assert result["detected_types"] == []


def test_email_is_confidential():
    result = analyze_privacy(
        "Send the report to priya@example.com"
    )

    assert result["privacy_level"] == "CONFIDENTIAL"
    assert result["cloud_allowed"] is False
    assert "email" in result["detected_types"]


def test_phone_number_is_confidential():
    result = analyze_privacy(
        "Call the customer at 9876543210"
    )

    assert result["privacy_level"] == "CONFIDENTIAL"
    assert result["cloud_allowed"] is False
    assert "phone_number" in result["detected_types"]


def test_customer_id_is_confidential():
    result = analyze_privacy(
        "Customer ID: CUST-9281 needs support."
    )

    assert result["privacy_level"] == "CONFIDENTIAL"
    assert result["cloud_allowed"] is False
    assert "customer_id" in result["detected_types"]


def test_account_number_is_confidential():
    result = analyze_privacy(
        "Account number: ABC-78291"
    )

    assert result["privacy_level"] == "CONFIDENTIAL"
    assert result["cloud_allowed"] is False
    assert "account_number" in result["detected_types"]


def test_api_key_is_restricted():
    result = analyze_privacy(
        "API key: gsk_exampleSecretKey123456"
    )

    assert result["privacy_level"] == "RESTRICTED"
    assert result["cloud_allowed"] is False
    assert "api_key" in result["detected_types"]


def test_password_is_restricted():
    result = analyze_privacy(
        "password: MySecretPassword123"
    )

    assert result["privacy_level"] == "RESTRICTED"
    assert result["cloud_allowed"] is False
    assert "password_or_secret" in result["detected_types"]


def test_credit_card_like_number_is_restricted():
    result = analyze_privacy(
        "Card number: 4111 1111 1111 1111"
    )

    assert result["privacy_level"] == "RESTRICTED"
    assert result["cloud_allowed"] is False
    assert "credit_card_like" in result["detected_types"]


def test_multiple_sensitive_fields():
    result = analyze_privacy(
        """
        Customer ID: CUST-1001
        Email: customer@example.com
        Phone: 9876543210
        """
    )

    assert result["privacy_level"] == "CONFIDENTIAL"
    assert result["cloud_allowed"] is False

    assert "customer_id" in result["detected_types"]
    assert "email" in result["detected_types"]
    assert "phone_number" in result["detected_types"]


def test_restricted_overrides_confidential():
    result = analyze_privacy(
        """
        Email: employee@example.com
        API key: gsk_exampleSecretKey123456
        """
    )

    assert result["privacy_level"] == "RESTRICTED"
    assert result["cloud_allowed"] is False

    assert "email" in result["detected_types"]
    assert "api_key" in result["detected_types"]