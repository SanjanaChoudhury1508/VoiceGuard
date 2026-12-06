import hashlib
import json
from datetime import datetime, timezone

from voiceguard.storage.database import (
    DEFAULT_DATABASE_PATH,
    get_connection,
)

def hash_identifier(identifier: str) -> str:
    """Create a SHA-256 hash of an identifier."""
    return hashlib.sha256(
        identifier.encode("utf-8")
    ).hexdigest()


def calculate_payload_hash(payload: dict) -> str:
    """
    Generate a deterministic fingerprint of the original request.
    The original payload itself is not stored.
    """
    serialized = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )

    return hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()


def save_conversation(
    payload: dict,
    redacted_transcript: list[dict],
    violations: list[dict],
    risk: dict,
    database_path=DEFAULT_DATABASE_PATH,
) -> dict:
    """
    Save a conversation and its violations atomically.

    Identical duplicate requests return the existing result.
    Reusing a call_id with different content raises ValueError.
    """

    call_id = payload["call_id"]
    payload_hash = calculate_payload_hash(payload)

    connection = get_connection(database_path)

    try:
        # Acquire a write reservation before checking the call_id.
        connection.execute("BEGIN IMMEDIATE")

        existing = connection.execute(
            """
            SELECT payload_hash
            FROM conversations
            WHERE call_id = ?
            """,
            (call_id,),
        ).fetchone()

        if existing:
            if existing["payload_hash"] != payload_hash:
                raise ValueError(
                    "call_id already exists with different content"
                )

            connection.commit()

            return get_conversation(call_id, database_path)

        created_at = datetime.now(timezone.utc).isoformat()

        connection.execute(
            """
            INSERT INTO conversations (
                call_id,
                payload_hash,
                agent_id,
                customer_id_hash,
                transcript,
                risk_score,
                risk_level,
                compliant,
                requires_escalation,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                call_id,
                payload_hash,
                payload["agent_id"],
                hash_identifier(payload["customer_id"]),
                json.dumps(redacted_transcript),
                risk["risk_score"],
                risk["risk_level"],
                int(risk["compliant"]),
                int(risk["requires_escalation"]),
                created_at,
            ),
        )

        for violation in violations:
            connection.execute(
                """
                INSERT INTO violations (
                    call_id,
                    policy_id,
                    category,
                    severity,
                    evidence,
                    description
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    call_id,
                    violation["policy_id"],
                    violation["category"],
                    violation["severity"],
                    violation["evidence"],
                    violation["description"],
                ),
            )

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()

    return get_conversation(call_id, database_path)


def get_conversation(
    call_id: str,
    database_path=DEFAULT_DATABASE_PATH,
) -> dict | None:
    """Retrieve a conversation and its associated violations."""

    connection = get_connection(database_path)

    try:
        conversation = connection.execute(
            """
            SELECT *
            FROM conversations
            WHERE call_id = ?
            """,
            (call_id,),
        ).fetchone()

        if conversation is None:
            return None

        violations = connection.execute(
            """
            SELECT
                policy_id,
                category,
                severity,
                evidence,
                description
            FROM violations
            WHERE call_id = ?
            ORDER BY id
            """,
            (call_id,),
        ).fetchall()

        result = dict(conversation)

        result["transcript"] = json.loads(
            result["transcript"]
        )

        result["compliant"] = bool(result["compliant"])
        result["requires_escalation"] = bool(
            result["requires_escalation"]
        )

        result["violations"] = [
            dict(violation)
            for violation in violations
        ]

        return result

    finally:
        connection.close()
