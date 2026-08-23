import re


PRIVACY_PUBLIC = "PUBLIC"
PRIVACY_INTERNAL = "INTERNAL"
PRIVACY_CONFIDENTIAL = "CONFIDENTIAL"
PRIVACY_RESTRICTED = "RESTRICTED"


PRIVACY_ORDER = {
    PRIVACY_PUBLIC: 0,
    PRIVACY_INTERNAL: 1,
    PRIVACY_CONFIDENTIAL: 2,
    PRIVACY_RESTRICTED: 3,
}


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
        r"\b(?:gsk_|ghp_|github_pat_|sk-|AIza)"
        r"[A-Za-z0-9_\-]{8,}\b"
    ),

    "password_or_secret": re.compile(
        r"(?i)\b("
        r"password|passwd|secret|"
        r"access[_\s-]?token|"
        r"api[_\s-]?key"
        r")\s*[:=]\s*\S+"
    ),

    "customer_id": re.compile(
        r"(?i)\b(customer|client)[_\s-]?"
        r"(id|number|no\.?)"
        r"\s*[:#=-]?\s*[A-Za-z0-9\-]+\b"
    ),

    "employee_id": re.compile(
        r"(?i)\bemployee[_\s-]?"
        r"(id|number|no\.?)"
        r"\s*[:#=-]?\s*[A-Za-z0-9\-]+\b"
    ),

    "account_number": re.compile(
        r"(?i)\baccount[_\s-]?"
        r"(number|no|id)"
        r"\s*[:#=-]?\s*[A-Za-z0-9\-]+\b"
    ),

    "credit_card_like": re.compile(
        r"\b(?:\d[ -]*?){13,19}\b"
    ),
}


# ---------------------------------------------------------
# Explicit classification markers
# ---------------------------------------------------------

CLASSIFICATION_MARKERS = {
    PRIVACY_RESTRICTED: [
        re.compile(
            r"(?i)\[\s*restricted\s*\]"
        ),
        re.compile(
            r"(?i)\bclassification\s*:\s*restricted\b"
        ),
    ],

    PRIVACY_CONFIDENTIAL: [
        re.compile(
            r"(?i)\[\s*confidential\s*\]"
        ),
        re.compile(
            r"(?i)\bclassification\s*:\s*confidential\b"
        ),
        re.compile(
            r"(?i)\bcompany confidential\b"
        ),
    ],

    PRIVACY_INTERNAL: [
        re.compile(
            r"(?i)\[\s*internal\s*\]"
        ),
        re.compile(
            r"(?i)\bclassification\s*:\s*internal\b"
        ),
        re.compile(
            r"(?i)\binternal only\b"
        ),
    ],
}


def _higher_privacy_level(
    level_a: str,
    level_b: str,
) -> str:
    """
    Return whichever privacy level is stricter.
    """

    if (
        PRIVACY_ORDER[level_a]
        >= PRIVACY_ORDER[level_b]
    ):
        return level_a

    return level_b


def _validate_declared_level(
    declared_level: str | None,
) -> str | None:
    """
    Validate an explicitly supplied privacy level.
    """

    if declared_level is None:
        return None

    normalized = declared_level.strip().upper()

    if normalized not in PRIVACY_ORDER:
        raise ValueError(
            "Invalid privacy level. "
            "Expected PUBLIC, INTERNAL, "
            "CONFIDENTIAL, or RESTRICTED."
        )

    return normalized


def analyze_privacy(
    text: str,
    declared_level: str | None = None,
) -> dict:
    """
    Analyze request privacy completely locally.

    Privacy can come from:

    1. Explicit caller classification
    2. Classification markers in the text
    3. Sensitive-data detection

    The strictest result always wins.

    Only PUBLIC data is cloud-eligible in the
    current privacy policy.
    """

    declared_level = (
        _validate_declared_level(
            declared_level
        )
    )

    detected_types = []
    reasons = []

    detected_level = PRIVACY_PUBLIC

    # -----------------------------------------------------
    # 1. Detect sensitive data types
    # -----------------------------------------------------

    for data_type, pattern in PATTERNS.items():

        if pattern.search(text):

            detected_types.append(
                data_type
            )

    restricted_types = {
        "api_key",
        "password_or_secret",
        "credit_card_like",
    }

    confidential_types = {
        "email",
        "phone_number",
        "customer_id",
        "employee_id",
        "account_number",
    }

    if restricted_types.intersection(
        detected_types
    ):

        detected_level = (
            PRIVACY_RESTRICTED
        )

        reasons.append(
            "Sensitive credential or financial "
            "data detected."
        )

    elif confidential_types.intersection(
        detected_types
    ):

        detected_level = (
            PRIVACY_CONFIDENTIAL
        )

        reasons.append(
            "Personal, customer, employee, or "
            "account information detected."
        )

    # -----------------------------------------------------
    # 2. Look for explicit classification markers
    # -----------------------------------------------------

    marker_level = PRIVACY_PUBLIC

    for level, patterns in (
        CLASSIFICATION_MARKERS.items()
    ):

        if any(
            pattern.search(text)
            for pattern in patterns
        ):

            marker_level = (
                _higher_privacy_level(
                    marker_level,
                    level,
                )
            )

    if marker_level != PRIVACY_PUBLIC:

        reasons.append(
            f"{marker_level} classification "
            "marker detected."
        )

    # -----------------------------------------------------
    # 3. Combine detected + marker classifications
    # -----------------------------------------------------

    final_level = (
        _higher_privacy_level(
            detected_level,
            marker_level,
        )
    )

    # -----------------------------------------------------
    # 4. Explicit caller classification
    #
    # The caller may make classification stricter,
    # but can never downgrade detected sensitive data.
    # -----------------------------------------------------

    if declared_level is not None:

        previous_level = final_level

        final_level = (
            _higher_privacy_level(
                final_level,
                declared_level,
            )
        )

        reasons.append(
            f"Caller declared data as "
            f"{declared_level}."
        )

        if final_level != declared_level:
            reasons.append(
                "Detected privacy level was stricter "
                "than caller classification."
            )

        elif previous_level != final_level:
            reasons.append(
                "Caller classification increased "
                "the privacy level."
            )

    # -----------------------------------------------------
    # 5. Cloud policy
    #
    # Safest current policy:
    # only PUBLIC can leave the device.
    # -----------------------------------------------------

    cloud_allowed = (
        final_level == PRIVACY_PUBLIC
    )

    if not cloud_allowed:

        reasons.append(
            "Cloud processing blocked by "
            "privacy policy."
        )

    if not reasons:

        reasons.append(
            "No sensitive information detected."
        )

    return {
        "privacy_level": final_level,
        "cloud_allowed": cloud_allowed,
        "detected_types": detected_types,
        "declared_level": declared_level,
        "reasons": reasons,
    }


# ---------------------------------------------------------
# Manual tests
# ---------------------------------------------------------

if __name__ == "__main__":

    examples = [
        (
            "Explain what an API is.",
            None,
        ),

        (
            "Summarize this internal architecture.",
            "CONFIDENTIAL",
        ),

        (
            "Customer ID: CUST-9281",
            "PUBLIC",
        ),

        (
            "[INTERNAL] Project deployment plan",
            None,
        ),

        (
            "API key: gsk_exampleSecretKey123456",
            "PUBLIC",
        ),
    ]

    for text, declared_level in examples:

        result = analyze_privacy(
            text,
            declared_level=declared_level,
        )

        print(
            "\n" + "=" * 60
        )

        print("Request:", text)

        print(
            "Declared:",
            declared_level,
        )

        print(
            "Final privacy:",
            result["privacy_level"],
        )

        print(
            "Cloud allowed:",
            result["cloud_allowed"],
        )

        print(
            "Detected types:",
            result["detected_types"],
        )

        print(
            "Reasons:",
            result["reasons"],
        )