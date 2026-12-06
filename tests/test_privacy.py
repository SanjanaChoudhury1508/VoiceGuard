from voiceguard.privacy.redaction import (
    redact_text,
    redact_transcript,
    redact_violations,
)


def test_redacts_email():
    result = redact_text(
        "Contact customer@example.com for support."
    )

    assert "customer@example.com" not in result
    assert "[REDACTED_EMAIL]" in result


def test_redacts_indian_phone_number():
    result = redact_text(
        "Customer phone: 9876543210"
    )

    assert "9876543210" not in result
    assert "[REDACTED_PHONE]" in result


def test_redacts_aadhaar_like_identifier():
    result = redact_text(
        "Aadhaar: 1234 5678 9012"
    )

    assert "1234 5678 9012" not in result
    assert "[REDACTED_AADHAAR]" in result


def test_redacts_pan_like_identifier():
    result = redact_text(
        "PAN: ABCDE1234F"
    )

    assert "ABCDE1234F" not in result
    assert "[REDACTED_PAN]" in result


def test_redacts_multiple_pii_values():
    result = redact_text(
        "Email customer@example.com, phone 9876543210"
    )

    assert "customer@example.com" not in result
    assert "9876543210" not in result
    assert "[REDACTED_EMAIL]" in result
    assert "[REDACTED_PHONE]" in result


def test_redacts_transcript_without_mutating_original():
    transcript = [
        {
            "speaker": "customer",
            "text": "My email is customer@example.com",
        },
        {
            "speaker": "agent",
            "text": "Your phone is 9876543210",
        },
    ]

    redacted = redact_transcript(transcript)

    assert "customer@example.com" in transcript[0]["text"]
    assert "9876543210" in transcript[1]["text"]

    assert "[REDACTED_EMAIL]" in redacted[0]["text"]
    assert "[REDACTED_PHONE]" in redacted[1]["text"]


def test_redacts_violation_evidence_without_mutating_original():
    violations = [
        {
            "policy_id": "POL-002",
            "category": "Sensitive Information Disclosure",
            "severity": "Critical",
            "speaker": "agent",
            "evidence": "Your email is customer@example.com",
            "description": "Sensitive information disclosed.",
        }
    ]

    redacted = redact_violations(violations)

    assert "customer@example.com" in violations[0]["evidence"]
    assert "customer@example.com" not in redacted[0]["evidence"]
    assert "[REDACTED_EMAIL]" in redacted[0]["evidence"]


def test_preserves_text_without_pii():
    original = "Your request has been successfully received."

    assert redact_text(original) == original
