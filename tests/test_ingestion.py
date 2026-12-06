import pytest
from pydantic import ValidationError

from voiceguard.api.schemas import ConversationRequest
from voiceguard.ingestion.processor import process_conversation


def valid_payload():
    return {
        "call_id": "CALL_001",
        "agent_id": "AGENT_01",
        "customer_id": "USER_101",
        "transcript": [
            {
                "speaker": "customer",
                "text": "Can you guarantee a 20% return?",
            },
            {
                "speaker": "agent",
                "text": "I cannot guarantee investment returns.",
            },
        ],
    }


def test_valid_conversation_is_accepted():
    conversation = ConversationRequest(**valid_payload())

    assert conversation.call_id == "CALL_001"
    assert len(conversation.transcript) == 2


def test_empty_call_id_is_rejected():
    payload = valid_payload()
    payload["call_id"] = ""

    with pytest.raises(ValidationError):
        ConversationRequest(**payload)


def test_whitespace_only_call_id_is_rejected():
    payload = valid_payload()
    payload["call_id"] = "   "

    with pytest.raises(ValidationError):
        ConversationRequest(**payload)


def test_empty_transcript_is_rejected():
    payload = valid_payload()
    payload["transcript"] = []

    with pytest.raises(ValidationError):
        ConversationRequest(**payload)


def test_invalid_speaker_is_rejected():
    payload = valid_payload()
    payload["transcript"][0]["speaker"] = "unknown"

    with pytest.raises(ValidationError):
        ConversationRequest(**payload)


def test_whitespace_only_message_is_rejected():
    payload = valid_payload()
    payload["transcript"][0]["text"] = "   "

    with pytest.raises(ValidationError):
        ConversationRequest(**payload)


def test_unexpected_fields_are_rejected():
    payload = valid_payload()
    payload["unexpected_field"] = "not allowed"

    with pytest.raises(ValidationError):
        ConversationRequest(**payload)


def test_processor_normalizes_conversation():
    payload = valid_payload()
    payload["transcript"][0]["text"] = "  Hello customer!  "

    conversation = ConversationRequest(**payload)
    result = process_conversation(conversation)

    assert result["call_id"] == "CALL_001"
    assert result["transcript"][0]["text"] == "Hello customer!"
    assert result["transcript"][0]["speaker"] == "customer"