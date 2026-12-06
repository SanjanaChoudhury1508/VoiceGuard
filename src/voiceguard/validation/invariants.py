from voiceguard.policies.catalogue import POLICY_CATALOGUE
from voiceguard.risk.scorer import calculate_risk

VALID_SEVERITIES = {"Critical", "High", "Medium", "Low"}


def validate_analysis(violations: list[dict], risk: dict) -> None:
    """
    Verify that policy violations and risk results
    satisfy VoiceGuard's defined invariants.

    Raises ValueError when an invariant is violated.
    """

    # INV-01 and INV-02: Validate every violation.
    for violation in violations:
        policy_id = violation.get("policy_id")
        severity = violation.get("severity")

        if policy_id not in POLICY_CATALOGUE:
            raise ValueError(f"Unknown policy ID: {policy_id}")

        if severity not in VALID_SEVERITIES:
            raise ValueError(f"Invalid severity: {severity}")

    # INV-03: Risk score must be within the allowed range.
    score = risk.get("risk_score")

    if not isinstance(score, int) or isinstance(score, bool):
        raise ValueError("Risk score must be an integer")

    if not 0 <= score <= 100:
        raise ValueError("Risk score must be between 0 and 100")

    # INV-08: Recalculate the expected risk result.
    expected_risk = calculate_risk(violations)

    if risk != expected_risk:
        raise ValueError("Risk result is inconsistent with detected violations")

    # INV-04: Critical violation must produce Critical risk.
    has_critical = any(
        violation["severity"] == "Critical"
        for violation in violations
    )

    if has_critical and risk["risk_level"] != "CRITICAL":
        raise ValueError("Critical violation must produce Critical risk")

    # INV-05: High and Critical risk must require escalation.
    if risk["risk_level"] in {"HIGH", "CRITICAL"}:
        if risk["requires_escalation"] is not True:
            raise ValueError("High or Critical risk requires escalation")

    # INV-06 and INV-07: Compliance must match violation status.
    expected_compliance = len(violations) == 0

    if risk["compliant"] is not expected_compliance:
        raise ValueError("Compliance status contradicts detected violations")
