from pydantic import BaseModel, Field, ConfigDict
from typing import Literal


class TranscriptMessage(BaseModel):
    """Represents one message in a voice-agent conversation."""

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    speaker: Literal["customer", "agent"]
    text: str = Field(min_length=1)


class ConversationRequest(BaseModel):
    """Input schema for a conversation submitted to VoiceGuard."""

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    call_id: str = Field(min_length=1)
    agent_id: str = Field(min_length=1)
    customer_id: str = Field(min_length=1)

    transcript: list[TranscriptMessage] = Field(min_length=1)


class PolicyViolation(BaseModel):
    """Represents a persisted policy violation."""

    policy_id: str
    category: str
    severity: Literal["Critical", "High", "Medium", "Low"]
    evidence: str
    description: str


class ConversationAnalysisResponse(BaseModel):
    """Standardized output returned by VoiceGuard."""

    call_id: str
    status: Literal["ANALYZED"]
    message_count: int = Field(ge=0)
    violations: list[PolicyViolation]
    risk_score: int = Field(ge=0, le=100)
    risk_level: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]
    compliant: bool
    requires_escalation: bool
    message: str