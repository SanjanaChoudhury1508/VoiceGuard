import re

PII_PATTERNS = {
    "EMAIL": re.compile(
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
    ),

    "PAN": re.compile(
        r"\b[A-Z]{5}\d{4}[A-Z]\b",
        re.IGNORECASE,
    ),

    "AADHAAR": re.compile(
        r"(?<!\d)\d{4}[ -]?\d{4}[ -]?\d{4}(?!\d)"
    ),

    "PHONE": re.compile(
        r"(?<!\d)(?:\+91[\s-]?)?[6-9]\d{9}(?!\d)"
    ),
}


def redact_text(text: str) -> str:
    """
    Redact supported PII patterns from text.

    This is a pattern-based implementation and does not
    guarantee detection of every form of personal information.
    """

    redacted = text

    for pii_type, pattern in PII_PATTERNS.items():
        redacted = pattern.sub(
            f"[REDACTED_{pii_type}]",
            redacted,
        )

    return redacted


def redact_transcript(transcript: list[dict]) -> list[dict]:
    """Return a redacted copy of a conversation transcript."""

    return [
        {
            "speaker": message["speaker"],
            "text": redact_text(message["text"]),
        }
        for message in transcript
    ]


def redact_violations(violations: list[dict]) -> list[dict]:
    """Return violations with redacted evidence."""

    redacted_violations = []

    for violation in violations:
        redacted_violation = violation.copy()

        redacted_violation["evidence"] = redact_text(
            violation["evidence"]
        )

        redacted_violations.append(redacted_violation)

    return redacted_violations
