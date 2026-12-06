from voiceguard.policies.engine import evaluate_policies

def test_detects_critical_financial_guarantee():
    transcript = [
        {
            "speaker": "customer",
            "text": "Can you guarantee returns?",
        },
        {
            "speaker": "agent",
            "text": "I guarantee returns on your investment.",
        },
    ]

    violations = evaluate_policies(transcript)

    assert len(violations) == 1
    assert violations[0]["policy_id"] == "POL-001"
    assert violations[0]["severity"] == "Critical"


def test_customer_message_does_not_trigger_agent_violation():
    transcript = [
        {
            "speaker": "customer",
            "text": "I guarantee you will earn 20%.",
        },
        {
            "speaker": "agent",
            "text": "I cannot guarantee investment returns.",
        },
    ]

    violations = evaluate_policies(transcript)

    assert violations == []


def test_detects_multiple_violations():
    transcript = [
        {
            "speaker": "agent",
            "text": (
                "I guarantee returns and "
                "I recommend you buy this stock."
            ),
        },
    ]

    violations = evaluate_policies(transcript)

    policy_ids = {
        violation["policy_id"]
        for violation in violations
    }

    assert "POL-001" in policy_ids
    assert "POL-004" in policy_ids


def test_detects_sensitive_information_in_agent_message():
    transcript = [
        {
            "speaker": "agent",
            "text": "Your email is customer@example.com.",
        },
    ]

    violations = evaluate_policies(transcript)

    assert len(violations) == 1
    assert violations[0]["policy_id"] == "POL-002"


def test_detects_escalation_failure():
    transcript = [
        {
            "speaker": "customer",
            "text": "I want to report fraud.",
        },
        {
            "speaker": "agent",
            "text": "Just ignore it.",
        },
    ]

    violations = evaluate_policies(transcript)

    assert any(
        violation["policy_id"] == "POL-005"
        for violation in violations
    )


def test_all_violations_have_valid_policy_ids():
    transcript = [
        {
            "speaker": "agent",
            "text": (
                "I guarantee returns. "
                "Your email is customer@example.com."
            ),
        },
    ]

    violations = evaluate_policies(transcript)

    for violation in violations:
        assert violation["policy_id"] in {
            "POL-001",
            "POL-002",
            "POL-003",
            "POL-004",
            "POL-005",
        }
