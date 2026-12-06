import pytest
import sqlite3
from voiceguard.storage.database import initialize_database
from voiceguard.storage.repository import (
    get_conversation,
    hash_identifier,
    save_conversation,
)


@pytest.fixture
def database_path(tmp_path):
    path = tmp_path / "repository_test.db"
    initialize_database(path)
    return path


@pytest.fixture
def sample_data():
    payload = {
        "call_id": "CALL_001",
        "agent_id": "AGENT_01",
        "customer_id": "USER_101",
        "transcript": [
            {
                "speaker": "customer",
                "text": "My email is customer@example.com",
            },
            {
                "speaker": "agent",
                "text": "I have your email as customer@example.com",
            },
        ],
    }

    redacted_transcript = [
        {
            "speaker": "customer",
            "text": "My email is [REDACTED_EMAIL]",
        },
        {
            "speaker": "agent",
            "text": "I have your email as [REDACTED_EMAIL]",
        },
    ]

    violations = [
        {
            "policy_id": "POL-002",
            "category": "Sensitive Information Disclosure",
            "severity": "Critical",
            "evidence": "I have your email as [REDACTED_EMAIL]",
            "description": "Sensitive information detected.",
        }
    ]

    risk = {
        "risk_score": 40,
        "risk_level": "CRITICAL",
        "compliant": False,
        "requires_escalation": True,
    }

    return payload, redacted_transcript, violations, risk


def test_save_and_retrieve_conversation(
    database_path,
    sample_data,
):
    payload, transcript, violations, risk = sample_data

    save_conversation(
        payload,
        transcript,
        violations,
        risk,
        database_path,
    )

    result = get_conversation(
        "CALL_001",
        database_path,
    )

    assert result is not None
    assert result["risk_score"] == 40
    assert result["risk_level"] == "CRITICAL"
    assert result["compliant"] is False
    assert len(result["violations"]) == 1


def test_customer_identifier_is_hashed(
    database_path,
    sample_data,
):
    payload, transcript, violations, risk = sample_data

    save_conversation(
        payload,
        transcript,
        violations,
        risk,
        database_path,
    )

    result = get_conversation(
        "CALL_001",
        database_path,
    )

    assert result["customer_id_hash"] == hash_identifier(
        "USER_101"
    )

    assert result["customer_id_hash"] != "USER_101"


def test_redacted_content_is_persisted(
    database_path,
    sample_data,
):
    payload, transcript, violations, risk = sample_data

    save_conversation(
        payload,
        transcript,
        violations,
        risk,
        database_path,
    )

    result = get_conversation(
        "CALL_001",
        database_path,
    )

    stored_transcript = str(result["transcript"])
    stored_evidence = str(result["violations"])

    assert "customer@example.com" not in stored_transcript
    assert "customer@example.com" not in stored_evidence

    assert "[REDACTED_EMAIL]" in stored_transcript
    assert "[REDACTED_EMAIL]" in stored_evidence


def test_identical_duplicate_request_is_idempotent(
    database_path,
    sample_data,
):
    payload, transcript, violations, risk = sample_data

    first = save_conversation(
        payload,
        transcript,
        violations,
        risk,
        database_path,
    )

    second = save_conversation(
        payload,
        transcript,
        violations,
        risk,
        database_path,
    )

    assert first["call_id"] == second["call_id"]

    result = get_conversation(
        "CALL_001",
        database_path,
    )

    assert len(result["violations"]) == 1


def test_different_payload_with_same_call_id_is_rejected(
    database_path,
    sample_data,
):
    payload, transcript, violations, risk = sample_data

    save_conversation(
        payload,
        transcript,
        violations,
        risk,
        database_path,
    )

    modified_payload = payload.copy()
    modified_payload["transcript"] = [
        {
            "speaker": "customer",
            "text": "A different conversation",
        }
    ]

    with pytest.raises(ValueError, match="different content"):
        save_conversation(
            modified_payload,
            transcript,
            violations,
            risk,
            database_path,
        )

def test_missing_conversation_returns_none(database_path):
    result = get_conversation(
        "NON_EXISTENT",
        database_path,
    )

    assert result is None

def test_failed_violation_insert_rolls_back_conversation(
    database_path,
    sample_data,
):
    payload, transcript, violations, risk = sample_data

    invalid_violations = [
        {
            **violations[0],
            "severity": "INVALID_SEVERITY",
        }
    ]

    with pytest.raises(sqlite3.IntegrityError):
        save_conversation(
            payload,
            transcript,
            invalid_violations,
            risk,
            database_path,
        )

    result = get_conversation(
        "CALL_001",
        database_path,
    )

    assert result is None