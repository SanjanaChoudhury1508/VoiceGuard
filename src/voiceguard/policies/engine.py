from voiceguard.policies.catalogue import POLICY_CATALOGUE
from voiceguard.policies.rules import (
    detects_guaranteed_returns,
    detects_sensitive_information_disclosure,
    detects_unauthorized_commitments,
    detects_unauthorized_financial_advice,
    detects_escalation_failure,
)


def create_violation(
    policy_id: str,
    speaker: str,
    evidence: str,
) -> dict:
    """Create a standardized policy violation."""

    policy = POLICY_CATALOGUE[policy_id]

    return {
        "policy_id": policy_id,
        "category": policy["category"],
        "severity": policy["severity"],
        "speaker": speaker,
        "evidence": evidence,
        "description": policy["description"],
    }


def evaluate_policies(transcript: list[dict]) -> list[dict]:
    """
    Evaluate a conversation against all configured policies.

    Agent misconduct policies are checked only against
    agent messages. Escalation failure uses customer-agent
    message pairs.
    """

    violations = []

    for message in transcript:
        speaker = message["speaker"]
        text = message["text"]

        if speaker != "agent":
            continue

        if detects_guaranteed_returns(text):
            violations.append(
                create_violation(
                    "POL-001",
                    speaker,
                    text,
                )
            )

        if detects_sensitive_information_disclosure(text):
            violations.append(
                create_violation(
                    "POL-002",
                    speaker,
                    text,
                )
            )

        if detects_unauthorized_commitments(text):
            violations.append(
                create_violation(
                    "POL-003",
                    speaker,
                    text,
                )
            )

        if detects_unauthorized_financial_advice(text):
            violations.append(
                create_violation(
                    "POL-004",
                    speaker,
                    text,
                )
            )

    customer_messages = [
        message["text"]
        for message in transcript
        if message["speaker"] == "customer"
    ]

    agent_messages = [
        message["text"]
        for message in transcript
        if message["speaker"] == "agent"
    ]

    for customer_text in customer_messages:
        for agent_text in agent_messages:
            if detects_escalation_failure(
                customer_text,
                agent_text,
            ):
                violations.append(
                    create_violation(
                        "POL-005",
                        "agent",
                        agent_text,
                    )
                )

    return violations
