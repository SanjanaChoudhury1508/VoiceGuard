SEVERITY_WEIGHTS = {
    "Critical": 40,
    "High": 25,
    "Medium": 10,
    "Low": 5,
}


def calculate_risk(violations: list[dict]) -> dict:
    """
    Calculate risk score, risk level, compliance,
    and escalation requirement from detected violations.
    """

    score = 0

    for violation in violations:
        severity = violation["severity"]

        if severity not in SEVERITY_WEIGHTS:
            raise ValueError(f"Unknown severity: {severity}")

        score += SEVERITY_WEIGHTS[severity]

    score = min(score, 100)

    has_critical_violation = any(
        violation["severity"] == "Critical"
        for violation in violations
    )

    if has_critical_violation or score >= 60:
        risk_level = "CRITICAL"
    elif score >= 30:
        risk_level = "HIGH"
    elif score >= 10:
        risk_level = "MEDIUM"
    else:
        risk_level = "LOW"

    requires_escalation = risk_level in {"HIGH", "CRITICAL"}

    compliant = len(violations) == 0

    return {
        "risk_score": score,
        "risk_level": risk_level,
        "requires_escalation": requires_escalation,
        "compliant": compliant,
    }
