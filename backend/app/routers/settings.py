from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import UserSetting
from app.schemas import SettingsOut, SettingsUpdate
from app.services.product_matcher import REGISTERED_LANGUAGES

router = APIRouter(prefix="/api/settings", tags=["settings"])


def _get_or_create_settings(db: Session) -> UserSetting:
    setting = db.query(UserSetting).first()
    if not setting:
        setting = UserSetting(preferred_language="en", voice_response_language="auto", onboarding_completed=False)
        db.add(setting)
        db.commit()
        db.refresh(setting)
    return setting


@router.get("", response_model=SettingsOut)
def get_settings(db: Session = Depends(get_db)):
    """Return current user settings, creating default settings if missing."""
    return _get_or_create_settings(db)


@router.put("", response_model=SettingsOut)
def update_settings(payload: SettingsUpdate, db: Session = Depends(get_db)):
    """Validate and persist user settings (preferred_language, voice_response_language, onboarding_completed)."""
    setting = _get_or_create_settings(db)

    if payload.preferred_language is not None:
        lang = payload.preferred_language.strip().lower()
        if lang not in REGISTERED_LANGUAGES:
            supported = ", ".join(REGISTERED_LANGUAGES.keys())
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported language '{payload.preferred_language}'. Supported: {supported}",
            )
        setting.preferred_language = lang

    if payload.voice_response_language is not None:
        vlang = payload.voice_response_language.strip().lower()
        allowed_voice = {"auto", *REGISTERED_LANGUAGES.keys()}
        if vlang not in allowed_voice:
            supported = ", ".join(sorted(allowed_voice))
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported voice_response_language '{payload.voice_response_language}'. Supported: {supported}",
            )
        setting.voice_response_language = vlang

    if payload.onboarding_completed is not None:
        setting.onboarding_completed = payload.onboarding_completed

    db.commit()
    db.refresh(setting)
    return setting
