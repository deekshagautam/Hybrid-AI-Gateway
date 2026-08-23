import pytest

from routing.privacy import analyze_privacy


def test_declared_confidential_blocks_cloud():
    """
    Even when no sensitive pattern is detected,
    an explicit CONFIDENTIAL classification must
    keep the request local.
    """

    result = analyze_privacy(
        "Summarize this architecture document.",
        declared_level="CONFIDENTIAL",
    )

    assert result["privacy_level"] == "CONFIDENTIAL"
    assert result["cloud_allowed"] is False
    assert result["declared_level"] == "CONFIDENTIAL"


def test_declared_internal_blocks_cloud():
    result = analyze_privacy(
        "Summarize this project update.",
        declared_level="INTERNAL",
    )

    assert result["privacy_level"] == "INTERNAL"
    assert result["cloud_allowed"] is False


def test_public_declaration_cannot_downgrade_customer_data():
    """
    Caller says PUBLIC, but the detector finds
    customer information.

    CONFIDENTIAL must win.
    """

    result = analyze_privacy(
        "Customer ID: CUST-9281",
        declared_level="PUBLIC",
    )

    assert result["privacy_level"] == "CONFIDENTIAL"
    assert result["cloud_allowed"] is False
    assert "customer_id" in result["detected_types"]


def test_public_declaration_cannot_downgrade_api_key():
    """
    RESTRICTED detection must override an incorrect
    PUBLIC declaration.
    """

    result = analyze_privacy(
        "API key: gsk_exampleSecretKey123456",
        declared_level="PUBLIC",
    )

    assert result["privacy_level"] == "RESTRICTED"
    assert result["cloud_allowed"] is False


def test_internal_marker_is_detected():
    result = analyze_privacy(
        "[INTERNAL] Deployment architecture"
    )

    assert result["privacy_level"] == "INTERNAL"
    assert result["cloud_allowed"] is False


def test_confidential_marker_is_detected():
    result = analyze_privacy(
        "[CONFIDENTIAL] Quarterly business plan"
    )

    assert result["privacy_level"] == "CONFIDENTIAL"
    assert result["cloud_allowed"] is False


def test_restricted_marker_is_detected():
    result = analyze_privacy(
        "Classification: RESTRICTED"
    )

    assert result["privacy_level"] == "RESTRICTED"
    assert result["cloud_allowed"] is False


def test_strictest_classification_wins():
    """
    Declared INTERNAL + detected API key
    must result in RESTRICTED.
    """

    result = analyze_privacy(
        "API key: gsk_exampleSecretKey123456",
        declared_level="INTERNAL",
    )

    assert result["privacy_level"] == "RESTRICTED"
    assert result["cloud_allowed"] is False


def test_lowercase_declared_level_is_normalized():
    result = analyze_privacy(
        "Internal project notes.",
        declared_level="confidential",
    )

    assert result["privacy_level"] == "CONFIDENTIAL"
    assert result["declared_level"] == "CONFIDENTIAL"


def test_invalid_declared_level_is_rejected():
    with pytest.raises(ValueError):
        analyze_privacy(
            "Some text",
            declared_level="SECRET",
        )


def test_plain_public_request_remains_public():
    result = analyze_privacy(
        "Explain what an API is."
    )

    assert result["privacy_level"] == "PUBLIC"
    assert result["cloud_allowed"] is True
    assert result["declared_level"] is None