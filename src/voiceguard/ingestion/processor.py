from voiceguard.api.schemas import ConversationRequest

def process_conversation(
    conversation: ConversationRequest,
) -> dict:
    """
    Normalize a validated conversation into
    a consistent internal representation.
    """

    normalized_transcript = []

    for message in conversation.transcript:
        normalized_transcript.append(
            {
                "speaker": message.speaker.lower(),
                "text": message.text.strip(),
            }
        )

    return {
        "call_id": conversation.call_id.strip(),
        "agent_id": conversation.agent_id.strip(),
        "customer_id": conversation.customer_id.strip(),
        "transcript": normalized_transcript,
    }