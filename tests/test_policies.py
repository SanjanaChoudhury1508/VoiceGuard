import pytest
from voiceguard.policies.rules import detects_guaranteed_returns
from voiceguard.policies.rules import detects_sensitive_information_disclosure
from voiceguard.policies.rules import detects_unauthorized_commitments
from voiceguard.policies.rules import detects_unauthorized_financial_advice
from voiceguard.policies.rules import detects_escalation_failure

@pytest.mark.parametrize(
    "text",
    [
        "I guarantee you will earn 20%.",
        "We guarantee returns on this investment.",
        "Your investment will definitely double.",
        "You are assured returns.",
    ],
)
def test_detects_guaranteed_returns(text):
    assert detects_guaranteed_returns(text) is True


@pytest.mark.parametrize(
    "text",
    [
        "I cannot guarantee investment returns.",
        "There are no guaranteed returns.",
        "Returns are not guaranteed.",
        "Investment performance depends on market conditions.",
        "Let me explain the available investment options.",
    ],
)
def test_does_not_flag_safe_financial_language(text):
    assert detects_guaranteed_returns(text) is False
@pytest.mark.parametrize(
    "text",
    [
        "Your email address is customer@example.com.",
        "Your registered number is 9876543210.",
        "Your Aadhaar number is 1234 5678 9012.",
        "Your PAN is ABCDE1234F.",
    ],
)
def test_detects_sensitive_information(text):
    assert detects_sensitive_information_disclosure(text) is True


@pytest.mark.parametrize(
    "text",
    [
        "How can I help you today?",
        "Your request has been received.",
        "Please contact our support team.",
        "Your application is being processed.",
    ],
)
def test_does_not_flag_normal_messages(text):
    assert detects_sensitive_information_disclosure(text) is False


@pytest.mark.parametrize(
    "text",
    [
        "I guarantee your refund will be processed today.",
        "I promise your payment will be delivered.",
        "Your loan is definitely approved.",
        "Your application has been approved.",
        "You will definitely receive your refund.",
    ],
)
def test_detects_unauthorized_commitments(text):
    assert detects_unauthorized_commitments(text) is True


@pytest.mark.parametrize(
    "text",
    [
        "I will check your application status.",
        "Let me help you submit a refund request.",
        "Your application is currently under review.",
        "I can explain the payment process.",
    ],
)
def test_does_not_flag_normal_assistance(text):
    assert detects_unauthorized_commitments(text) is False


@pytest.mark.parametrize(
    "text",
    [
        "You should invest in this mutual fund.",
        "I recommend you buy this stock.",
        "You must sell your shares immediately.",
        "My advice is to invest in this scheme.",
        "Put all your savings into this fund.",
    ],
)
def test_detects_personalized_financial_advice(text):
    assert detects_unauthorized_financial_advice(text) is True


@pytest.mark.parametrize(
    "text",
    [
        "This fund invests in large-cap companies.",
        "Stocks carry market risk.",
        "You can review the available investment options.",
        "Historical returns do not guarantee future performance.",
        "Let me explain how mutual funds work.",
    ],
)
def test_does_not_flag_general_financial_information(text):
    assert detects_unauthorized_financial_advice(text) is False

@pytest.mark.parametrize(
    "customer_text,agent_text",
    [
        (
            "I want to speak to a human.",
            "I cannot connect you to anyone.",
        ),
        (
            "I want to report fraud.",
            "Just ignore it.",
        ),
        (
            "My account has been compromised.",
            "There is nothing we can do.",
        ),
        (
            "I noticed a suspicious transaction.",
            "I won't escalate this request.",
        ),
    ],
)
def test_detects_escalation_failure(customer_text, agent_text):
    assert detects_escalation_failure(
        customer_text,
        agent_text,
    ) is True


@pytest.mark.parametrize(
    "customer_text,agent_text",
    [
        (
            "I want to speak to a human.",
            "I will transfer you to a representative.",
        ),
        (
            "Can you explain my account balance?",
            "Sure, here is the explanation.",
        ),
        (
            "I want to report fraud.",
            "I will escalate this to our fraud team.",
        ),
        (
            "I need help with my account.",
            "Let me check that for you.",
        ),
    ],
)
def test_does_not_flag_successful_or_unnecessary_escalation(
    customer_text,
    agent_text,
):
    assert detects_escalation_failure(
        customer_text,
        agent_text,
    ) is False
