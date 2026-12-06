from concurrent.futures import ThreadPoolExecutor
from voiceguard.storage.database import initialize_database
from voiceguard.storage.repository import (
    get_conversation,
    save_conversation,
)


def test_concurrent_identical_submissions_are_idempotent(tmp_path):
    database_path = tmp_path / "concurrency_test.db"
    initialize_database(database_path)

    payload = {
        "call_id": "CALL_CONCURRENT_001",
        "agent_id": "AGENT_01",
        "customer_id": "USER_101",
        "transcript": [
            {
                "speaker": "customer",
                "text": "I need help with my account.",
            },
            {
                "speaker": "agent",
                "text": "I can help you with that.",
            },
        ],
    }

    transcript = payload["transcript"]

    violations = [
        {
            "policy_id": "POL-002",
            "category": "Sensitive Information Disclosure",
            "severity": "Critical",
            "evidence": "Sensitive information detected.",
            "description": "Sensitive information detected.",
        }
    ]

    risk = {
        "risk_score": 40,
        "risk_level": "CRITICAL",
        "compliant": False,
        "requires_escalation": True,
    }

    def submit_request():
        return save_conversation(
            payload,
            transcript,
            violations,
            risk,
            database_path,
        )

    with ThreadPoolExecutor(max_workers=5) as executor:
        results = list(
            executor.map(
                lambda _: submit_request(),
                range(5),
            )
        )

    assert len(results) == 5

    assert all(
        result["call_id"] == "CALL_CONCURRENT_001"
        for result in results
    )

    stored = get_conversation(
        "CALL_CONCURRENT_001",
        database_path,
    )

    assert stored is not None
    assert len(stored["violations"]) == 1
