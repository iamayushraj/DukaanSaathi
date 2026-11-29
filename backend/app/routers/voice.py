import logging
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import VoiceRequest, VoiceResponse, VoiceTranscribeResponse, WhisperStatusResponse
from app.services.voice_parser import parse_voice_command_with_alternatives
from app.services.whisper_stt import (
    EmptyAudioError,
    UnsupportedAudioFormatError,
    WhisperUnavailableError,
    whisper_service,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/voice", tags=["voice"])


@router.get("/whisper-status", response_model=WhisperStatusResponse)
def get_whisper_status():
    """Report startup-loaded Whisper STT status and active CPU/model configuration."""
    return whisper_service.get_status_info()


@router.post("/transcribe", response_model=VoiceTranscribeResponse)
async def transcribe_voice(
    file: UploadFile = File(...),
    language: Optional[str] = Form(default=None),
):
    """
    Transcribe uploaded microphone audio using the startup-loaded faster-whisper model.
    Never modifies database state or auto-saves any sale/inventory transaction.
    """
    try:
        audio_bytes = await file.read()
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Failed to read audio upload: {exc}") from exc
    finally:
        await file.close()

    try:
        result = await run_in_threadpool(
            whisper_service.transcribe_bytes,
            audio_bytes,
            filename=file.filename,
            content_type=file.content_type,
            language_hint=language,
        )
        return result
    except EmptyAudioError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except UnsupportedAudioFormatError as exc:
        raise HTTPException(status_code=415, detail=str(exc)) from exc
    except WhisperUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Whisper audio transcription failed")
        raise HTTPException(
            status_code=422,
            detail="Could not decode or transcribe the audio recording. Please try speaking again or type your command manually.",
        ) from exc


@router.post("/parse", response_model=VoiceResponse)
def parse_voice(payload: VoiceRequest, db: Session = Depends(get_db)):
    """Parse a voice transcript. Does NOT save anything to the database."""
    return parse_voice_command_with_alternatives(
        payload.transcript,
        db,
        payload.alternatives,
        preferred_language=payload.preferred_language,
        voice_response_language=payload.voice_response_language,
    )
