import re


PRIVACY_PUBLIC = "PUBLIC"
PRIVACY_INTERNAL = "INTERNAL"
PRIVACY_CONFIDENTIAL = "CONFIDENTIAL"
PRIVACY_RESTRICTED = "RESTRICTED"


# ---------------------------------------------------------
# Detection patterns
# ---------------------------------------------------------

PATTERNS = {
    "email": re.compile(
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
    ),

    "phone_number": re.compile(
        r"(?<!\d)(?:\+91[-\s]?)?[6-9]\d{9}(?!\d)"
    ),

    "api_key": re.compile(
        r"\b(?:gsk_|sk-|AIza)[A-Za-z0-9_\-]{10,}\b"
    ),

    "password_or_secret": re.compile(
        r"(?i)\b(password|passwd|secret|access[_\s-]?token|api[_\s-]?key)"
        r"\s*[:=]\s*\S+"
    ),

    "customer_id": re.compile(
        r"(?i)\b(customer|client)[_\s-]?(id|number)"
        r"\s*[:#=-]?\s*[A-Za-z0-9\-]+\b"
    ),

    "account_number": re.compile(
        r"(?i)\baccount[_\s-]?(number|no|id)"
        r"\s*[:#=-]?\s*[A-Za-z0-9\-]+\b"
    ),

    "credit_card_like": re.compile(
        r"\b(?:\d[ -]*?){13,19}\b"
    ),
}


# ---------------------------------------------------------
# Privacy analysis
# ---------------------------------------------------------

def analyze_privacy(text: str) -> dict:
    """
    Analyze a request locally before any cloud processing.

    Returns:
        privacy_level
        cloud_allowed
        detected_types
        reasons
    """

    detected_types = []

    for data_type, pattern in PATTERNS.items():
        if pattern.search(text):
            detected_types.append(data_type)

    # -----------------------------------------------------
    # RESTRICTED
    #
    # Credentials/secrets should never go to cloud.
    # -----------------------------------------------------

    restricted_types = {
        "api_key",
        "password_or_secret",
        "credit_card_like",
    }

    if restricted_types.intersection(detected_types):

        return {
            "privacy_level": PRIVACY_RESTRICTED,
            "cloud_allowed": False,
            "detected_types": detected_types,
            "reasons": [
                "Sensitive credential or financial data detected.",
                "Cloud processing blocked by privacy policy.",
            ],
        }

    # -----------------------------------------------------
    # CONFIDENTIAL
    #
    # Personal/customer/account information.
    # -----------------------------------------------------

    confidential_types = {
        "email",
        "phone_number",
        "customer_id",
        "account_number",
    }

    if confidential_types.intersection(detected_types):

        return {
            "privacy_level": PRIVACY_CONFIDENTIAL,
            "cloud_allowed": False,
            "detected_types": detected_types,
            "reasons": [
                "Personal or customer information detected.",
                "Cloud processing blocked by privacy policy.",
            ],
        }

    # -----------------------------------------------------
    # PUBLIC
    # -----------------------------------------------------

    return {
        "privacy_level": PRIVACY_PUBLIC,
        "cloud_allowed": True,
        "detected_types": [],
        "reasons": [
            "No sensitive information detected."
        ],
    }


# ---------------------------------------------------------
# Quick manual test
# ---------------------------------------------------------

if __name__ == "__main__":

    examples = [
        "Explain what an API is.",

        "Send the report to priya@example.com",

        "Customer ID: CUST-9281 needs help.",

        "My API key is gsk_exampleSecretKey123456",

        "Account number: ABC-78291",
    ]

    for text in examples:

        result = analyze_privacy(text)

        print("\nRequest:")
        print(text)

        print("Privacy level:", result["privacy_level"])
        print("Cloud allowed:", result["cloud_allowed"])
        print("Detected:", result["detected_types"])