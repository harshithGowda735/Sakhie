"""Voice pipeline foundation routes (Mock Mode enabled; live Sarvam pending)."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.exceptions import AppError
from app.db.session import get_db
from app.schemas.voice import VoiceTurnRequest, VoiceTurnResponse
from app.services.speech_mock import process_mock_voice_turn

router = APIRouter(prefix="/voice", tags=["voice"])


@router.post("/turn", response_model=VoiceTurnResponse)
def voice_turn(
    payload: VoiceTurnRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> VoiceTurnResponse:
    """Process a voice turn in Mock Mode, or return 501 when live mode is requested."""
    if not settings.sakhie_mock_mode:
        raise AppError(
            code="sarvam_not_implemented",
            message=(
                "Live Sarvam AI integration is not implemented yet. "
                "Set SAKHIE_MOCK_MODE=true to use Mock Mode."
            ),
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
        )

    return process_mock_voice_turn(payload=payload, db=db)
