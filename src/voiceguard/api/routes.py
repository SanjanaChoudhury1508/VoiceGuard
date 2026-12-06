from fastapi import APIRouter, HTTPException
from voiceguard.api.schemas import (
    ConversationRequest,
    ConversationAnalysisResponse,
)
from voiceguard.ingestion.processor import process_conversation
from voiceguard.policies.engine import evaluate_policies
from voiceguard.privacy.redaction import (
    redact_transcript,
    redact_violations,
)
from voiceguard.risk.scorer import calculate_risk
from voiceguard.storage.database import (
    DEFAULT_DATABASE_PATH,
    initialize_database,
)
from voiceguard.storage.repository import save_conversation
from voiceguard.validation.invariants import validate_analysis

router = APIRouter()

DATABASE_PATH = DEFAULT_DATABASE_PATH


@router.post(
    "/analyze",
    response_model=ConversationAnalysisResponse,
)
def analyze_conversation(request: ConversationRequest):
    # 1. Process the incoming request.
    processed = process_conversation(request)

    # 2. Evaluate the original transcript in memory.
    violations = evaluate_policies(processed["transcript"])

    # 3. Calculate risk and verify invariants.
    risk = calculate_risk(violations)
    validate_analysis(violations, risk)

    # 4. Redact sensitive information before persistence.
    safe_transcript = redact_transcript(processed["transcript"])
    safe_violations = redact_violations(violations)

    # 5. Initialize the configured database.
    initialize_database(DATABASE_PATH)

    # 6. Persist the analysis.
    try:
        saved = save_conversation(
            payload=request.model_dump(),
            redacted_transcript=safe_transcript,
            violations=safe_violations,
            risk=risk,
            database_path=DATABASE_PATH,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc),
        ) from exc

    # 7. Return the persisted analysis.
    return {
        "status": "ANALYZED",
        "call_id": saved["call_id"],
        "message_count": len(processed["transcript"]),
        "violations": saved["violations"],
        "risk_score": saved["risk_score"],
        "risk_level": saved["risk_level"],
        "compliant": saved["compliant"],
        "requires_escalation": saved["requires_escalation"],
        "message": (
            "Conversation analyzed and persisted successfully."
        ),
    }
