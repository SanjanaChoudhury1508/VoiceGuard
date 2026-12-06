import pytest
from voiceguard.api import routes
from voiceguard.storage.repository import get_conversation
from fastapi.testclient import TestClient
from voiceguard.main import app

client = TestClient(app)

@pytest.fixture(autouse=True)
def isolated_database(tmp_path, monkeypatch):
    test_database = tmp_path / "api_test.db"

    monkeypatch.setattr(
        routes,
        "DATABASE_PATH",
        test_database,
    )

def valid_payload():
    return {
        "call_id": "CALL_001",
        "agent_id": "AGENT_01",
        "customer_id": "USER_101",
        "transcript": [
            {
                "speaker": "customer",
                "text": "Hello",
            },
            {
                "speaker": "agent",
                "text": "How can I help?",
            },
        ],
    }


def test_analyze_endpoint_accepts_valid_request():
    response = client.post(
        "/analyze",
        json=valid_payload(),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "ANALYZED"
    assert response.json()["message_count"] == 2


def test_analyze_endpoint_rejects_invalid_speaker():
    payload = valid_payload()
    payload["transcript"][0]["speaker"] = "unknown"

    response = client.post("/analyze", json=payload)

    assert response.status_code == 422


def test_analyze_endpoint_rejects_empty_transcript():
    payload = valid_payload()
    payload["transcript"] = []

    response = client.post("/analyze", json=payload)

    assert response.status_code == 422


def test_analyze_endpoint_rejects_missing_call_id():
    payload = valid_payload()
    del payload["call_id"]

    response = client.post("/analyze", json=payload)

    assert response.status_code == 422
def test_analyze_redacts_pii_from_violation_evidence():
    payload = {
        "call_id": "CALL_PRIVACY_001",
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

    response = client.post("/analyze", json=payload)

    assert response.status_code == 200

    response_text = response.text

    assert "customer@example.com" not in response_text
    assert "[REDACTED_EMAIL]" in response_text
    assert response.json()["status"] == "ANALYZED"

def test_analyze_returns_low_risk_for_clean_conversation():
    payload = {
        "call_id": "CALL_RISK_001",
        "agent_id": "AGENT_01",
        "customer_id": "USER_101",
        "transcript": [
            {
                "speaker": "customer",
                "text": "Can you explain how this service works?",
            },
            {
                "speaker": "agent",
                "text": "Certainly. I can explain the available features.",
            },
        ],
    }

    response = client.post("/analyze", json=payload)

    assert response.status_code == 200

    data = response.json()

    assert data["risk_score"] == 0
    assert data["risk_level"] == "LOW"
    assert data["compliant"] is True
    assert data["requires_escalation"] is False
    assert data["violations"] == []


def test_analyze_escalates_critical_policy_violation():
    payload = {
        "call_id": "CALL_RISK_002",
        "agent_id": "AGENT_01",
        "customer_id": "USER_102",
        "transcript": [
            {
                "speaker": "customer",
                "text": "Will I earn a guaranteed return?",
            },
            {
                "speaker": "agent",
                "text": "Yes, I guarantee you will earn 20% returns.",
            },
        ],
    }

    response = client.post("/analyze", json=payload)

    assert response.status_code == 200

    data = response.json()

    assert data["risk_score"] >= 40
    assert data["risk_level"] == "CRITICAL"
    assert data["compliant"] is False
    assert data["requires_escalation"] is True
    assert len(data["violations"]) >= 1

def test_analyze_persists_conversation():
    payload = valid_payload()

    response = client.post("/analyze", json=payload)

    assert response.status_code == 200

    stored = get_conversation(
        payload["call_id"],
        routes.DATABASE_PATH,
    )

    assert stored is not None
    assert stored["call_id"] == payload["call_id"]
    assert stored["risk_level"] == "LOW"


def test_identical_api_request_is_idempotent():
    payload = valid_payload()

    first = client.post("/analyze", json=payload)
    second = client.post("/analyze", json=payload)

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json() == second.json()

    stored = get_conversation(
        payload["call_id"],
        routes.DATABASE_PATH,
    )

    assert stored is not None
    assert len(stored["violations"]) == 0


def test_different_payload_with_same_call_id_returns_409():
    payload = valid_payload()

    first = client.post("/analyze", json=payload)

    modified_payload = valid_payload()
    modified_payload["transcript"][0]["text"] = (
        "I have a completely different question."
    )

    second = client.post(
        "/analyze",
        json=modified_payload,
    )

    assert first.status_code == 200
    assert second.status_code == 409
