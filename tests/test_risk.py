import pytest
from voiceguard.risk.scorer import calculate_risk

def make_violation(severity):
    return {"severity": severity}


def test_no_violations_means_low_risk_and_compliant():
    result = calculate_risk([])

    assert result["risk_score"] == 0
    assert result["risk_level"] == "LOW"
    assert result["compliant"] is True
    assert result["requires_escalation"] is False


def test_low_severity_scoring():
    result = calculate_risk([
        make_violation("Low")
    ])

    assert result["risk_score"] == 5
    assert result["risk_level"] == "LOW"
    assert result["compliant"] is False
    assert result["requires_escalation"] is False


def test_medium_severity_scoring():
    result = calculate_risk([
        make_violation("Medium")
    ])

    assert result["risk_score"] == 10
    assert result["risk_level"] == "MEDIUM"
    assert result["requires_escalation"] is False


def test_high_severity_requires_escalation():
    result = calculate_risk([
        make_violation("High"),
        make_violation("High"),
    ])

    assert result["risk_score"] == 50
    assert result["risk_level"] == "HIGH"
    assert result["requires_escalation"] is True


def test_critical_violation_forces_critical_risk():
    result = calculate_risk([
        make_violation("Critical")
    ])

    assert result["risk_score"] == 40
    assert result["risk_level"] == "CRITICAL"
    assert result["requires_escalation"] is True


def test_multiple_violations_are_accumulated():
    result = calculate_risk([
        make_violation("High"),
        make_violation("Medium"),
        make_violation("Low"),
    ])

    assert result["risk_score"] == 40
    assert result["risk_level"] == "HIGH"
    assert result["compliant"] is False


def test_risk_score_is_capped_at_100():
    result = calculate_risk([
        make_violation("Critical"),
        make_violation("Critical"),
        make_violation("Critical"),
    ])

    assert result["risk_score"] == 100
    assert result["risk_level"] == "CRITICAL"
    assert result["requires_escalation"] is True


def test_unknown_severity_is_rejected():
    with pytest.raises(ValueError):
        calculate_risk([
            make_violation("Unknown")
        ])
