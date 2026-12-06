import pytest

from voiceguard.risk.scorer import calculate_risk
from voiceguard.validation.invariants import validate_analysis

def make_violation(
    policy_id="POL-001",
    severity="Critical",
):
    return {
        "policy_id": policy_id,
        "severity": severity,
    }


def test_accepts_valid_clean_analysis():
    violations = []
    risk = calculate_risk(violations)

    validate_analysis(violations, risk)


def test_accepts_valid_critical_analysis():
    violations = [make_violation()]
    risk = calculate_risk(violations)

    validate_analysis(violations, risk)


def test_rejects_unknown_policy_id():
    violations = [
        make_violation(policy_id="POL-999")
    ]
    risk = calculate_risk(violations)

    with pytest.raises(ValueError, match="Unknown policy ID"):
        validate_analysis(violations, risk)


def test_rejects_invalid_severity():
    violations = [
        make_violation(severity="Extreme")
    ]

    # Construct a risk object separately because the scorer
    # should also reject unknown severities.
    risk = {
        "risk_score": 0,
        "risk_level": "LOW",
        "requires_escalation": False,
        "compliant": False,
    }

    with pytest.raises(ValueError, match="Invalid severity"):
        validate_analysis(violations, risk)


def test_rejects_score_above_100():
    violations = []

    risk = {
        "risk_score": 120,
        "risk_level": "CRITICAL",
        "requires_escalation": True,
        "compliant": True,
    }

    with pytest.raises(ValueError, match="between 0 and 100"):
        validate_analysis(violations, risk)


def test_rejects_critical_violation_with_low_risk():
    violations = [make_violation()]

    risk = {
        "risk_score": 0,
        "risk_level": "LOW",
        "requires_escalation": False,
        "compliant": False,
    }

    with pytest.raises(ValueError):
        validate_analysis(violations, risk)


def test_rejects_high_risk_without_escalation():
    violations = [make_violation(severity="High")]
    risk = calculate_risk(violations)

    risk["risk_level"] = "HIGH"
    risk["requires_escalation"] = False

    with pytest.raises(ValueError):
        validate_analysis(violations, risk)


def test_rejects_compliant_result_with_violations():
    violations = [make_violation()]
    risk = calculate_risk(violations)

    risk["compliant"] = True

    with pytest.raises(ValueError):
        validate_analysis(violations, risk)