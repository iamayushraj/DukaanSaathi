"""
Self-hosted faster-whisper speech-to-text service for DukaanSaathi.

Loads a single CPU/INT8 Whisper model on application startup (never per-request),
caches downloaded weights in a persistent directory (e.g. Docker volume /app/models),
auto-detects spoken Indian languages (Hindi, English, Hinglish, regional languages),
and handles empty/unclear speech or invalid audio containers gracefully.
"""

from __future__ import annotations

import logging
import os
import re
import tempfile
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

from app.services.multilingual_data import detect_language, normalise_lang_code

logger = logging.getLogger(__name__)

SUPPORTED_AUDIO_EXTENSIONS = {
    ".webm", ".ogg", ".opus", ".wav", ".mp3", ".mpeg", ".mp4", ".m4a", ".aac", ".flac",
}

SUPPORTED_MIME_PREFIXES = (
    "audio/",
    "video/webm",
    "video/mp4",
    "application/ogg",
)

# Max uploaded audio size (25 MB)
MAX_AUDIO_BYTES = 25 * 1024 * 1024

DEFAULT_INITIAL_PROMPT = (
    "Kirana shop voice command: Ramesh ko 2 kilo cheeni aur 1 kilo chawal becha, total 250 rupaye. "
    "Sold 2 kg sugar, wheat flour, cooking oil, milk, tea, biscuits, dal, soap. "
    "20 kilo sugar add karo. Aaj kitni sale hui?"
)

# Map MIME subtypes to temporary file extensions when filename lacks one
_MIME_TO_EXT = {
    "audio/webm": ".webm",
    "video/webm": ".webm",
    "audio/ogg": ".ogg",
    "application/ogg": ".ogg",
    "audio/opus": ".opus",
    "audio/wav": ".wav",
    "audio/x-wav": ".wav",
    "audio/wave": ".wav",
    "audio/mpeg": ".mp3",
    "audio/mp3": ".mp3",
    "audio/mp4": ".m4a",
    "video/mp4": ".mp4",
    "audio/m4a": ".m4a",
    "audio/x-m4a": ".m4a",
    "audio/aac": ".aac",
    "audio/flac": ".flac",
}


class UnsupportedAudioFormatError(ValueError):
    """Raised when the uploaded file is not a supported audio format."""


class EmptyAudioError(ValueError):
    """Raised when the uploaded audio file is empty."""


class WhisperUnavailableError(RuntimeError):
    """Raised when the local Whisper model is disabled or could not be loaded."""


@dataclass(frozen=True)
class WhisperConfig:
    enabled: bool
    model_size: str
    device: str
    compute_type: str
    cache_dir: str
    beam_size: int
    vad_filter: bool
    cpu_threads: int
    initial_prompt: str


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


def _default_cache_dir() -> str:
    if os.path.isdir("/app") and os.access("/app", os.W_OK):
        return "/app/models"
    return os.path.abspath(os.path.join("data", "models"))


def _default_cpu_threads() -> int:
    raw = os.getenv("WHISPER_CPU_THREADS", "").strip()
    if raw:
        val = max(0, int(raw))
        if val > 0:
            return val
    return min(4, os.cpu_count() or 4)


def load_whisper_config() -> WhisperConfig:
    return WhisperConfig(
        enabled=_env_bool("WHISPER_ENABLED", True),
        model_size=os.getenv("WHISPER_MODEL_SIZE", "small").strip() or "small",
        device=os.getenv("WHISPER_DEVICE", "cpu").strip() or "cpu",
        compute_type=os.getenv("WHISPER_COMPUTE_TYPE", "int8").strip() or "int8",
        cache_dir=os.getenv("WHISPER_CACHE_DIR", "").strip() or _default_cache_dir(),
        beam_size=max(1, int(os.getenv("WHISPER_BEAM_SIZE", "1"))),
        vad_filter=_env_bool("WHISPER_VAD_FILTER", False),
        cpu_threads=_default_cpu_threads(),
        initial_prompt=os.getenv("WHISPER_INITIAL_PROMPT", DEFAULT_INITIAL_PROMPT).strip()
        or DEFAULT_INITIAL_PROMPT,
    )


class WhisperSTTService:
    """Singleton manager holding the loaded faster-whisper WhisperModel instance."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._model: Any = None
        self._config: WhisperConfig = load_whisper_config()
        self._status: str = "uninitialized"
        self._error: Optional[str] = None

    @property
    def status(self) -> str:
        return self._status

    @property
    def config(self) -> WhisperConfig:
        return self._config

    def set_model_for_testing(self, model: Any, config: Optional[WhisperConfig] = None) -> None:
        """Inject a mock or pre-built WhisperModel (primarily for tests)."""
        with self._lock:
            self._model = model
            if config is not None:
                self._config = config
            self._status = "ready" if model is not None else "unavailable"
            self._error = None

    def init_model(self, force_reload: bool = False) -> str:
        """Load the configured Whisper model once at application startup."""
        with self._lock:
            if self._model is not None and not force_reload:
                return self._status

            self._config = load_whisper_config()
            if not self._config.enabled:
                self._status = "disabled"
                self._error = "Whisper transcription is disabled (WHISPER_ENABLED=false)."
                logger.info(self._error)
                return self._status

            os.makedirs(self._config.cache_dir, exist_ok=True)
            self._status = "loading"
            self._error = None

            try:
                from faster_whisper import WhisperModel  # type: ignore import-not-found
            except ImportError as exc:
                self._status = "unavailable"
                self._error = (
                    "faster-whisper package is not installed on this runtime. "
                    "Use manual text entry or run via Docker."
                )
                logger.warning("%s (%s)", self._error, exc)
                return self._status

            try:
                logger.info(
                    "Loading faster-whisper model '%s' (device=%s, compute_type=%s, cache_dir=%s)...",
                    self._config.model_size,
                    self._config.device,
                    self._config.compute_type,
                    self._config.cache_dir,
                )
                self._model = WhisperModel(
                    self._config.model_size,
                    device=self._config.device,
                    compute_type=self._config.compute_type,
                    download_root=self._config.cache_dir,
                    cpu_threads=self._config.cpu_threads,
                )
                self._status = "ready"
                self._error = None
                logger.info("faster-whisper model '%s' loaded successfully.", self._config.model_size)
            except Exception as exc:
                self._model = None
                self._status = "unavailable"
                self._error = f"Failed to initialize Whisper model '{self._config.model_size}': {exc}"
                logger.exception(self._error)

            return self._status

    def get_status_info(self) -> dict[str, Any]:
        cfg = self._config
        return {
            "status": self._status,
            "available": self._status == "ready" and self._model is not None,
            "model_size": cfg.model_size,
            "device": cfg.device,
            "compute_type": cfg.compute_type,
            "cache_dir": cfg.cache_dir,
            "error": self._error,
        }

    def _resolve_audio_extension(self, filename: Optional[str], content_type: Optional[str]) -> str:
        ext = Path(filename).suffix.lower() if filename else ""
        mime = (content_type or "").split(";")[0].strip().lower()

        if ext and ext not in SUPPORTED_AUDIO_EXTENSIONS:
            raise UnsupportedAudioFormatError(
                f"Unsupported audio file extension '{ext}'. Supported formats: {', '.join(sorted(SUPPORTED_AUDIO_EXTENSIONS))}."
            )

        if mime and mime != "application/octet-stream":
            if not any(mime.startswith(prefix) for prefix in SUPPORTED_MIME_PREFIXES):
                raise UnsupportedAudioFormatError(
                    f"Unsupported media type '{mime}'. Please upload an audio recording (webm, wav, mp3, ogg, m4a)."
                )

        if ext:
            return ext
        if mime in _MIME_TO_EXT:
            return _MIME_TO_EXT[mime]
        return ".webm"

    def _classify_detected_language(
        self,
        transcript: str,
        whisper_lang: Optional[str],
        preferred_language: Optional[str] = None,
    ) -> Optional[str]:
        """Determine DukaanSaathi language code ('hi', 'en', 'hing', 'bn', 'ta', etc.)."""
        cleaned = transcript.strip()
        if not cleaned:
            return normalise_lang_code(whisper_lang)

        has_devanagari = bool(re.search(r"[\u0900-\u097F]", cleaned))
        ascii_words = [w for w in re.findall(r"[A-Za-z]+", cleaned) if len(w) >= 2]
        # Mixed Devanagari + English shop terms (e.g. "20 kilo sugar add करो") -> Hinglish
        if has_devanagari and len(ascii_words) >= 1:
            return "hing"

        script_or_lexical = detect_language(cleaned, preferred_language=preferred_language)
        if script_or_lexical != "en":
            return script_or_lexical

        # Pure Latin script without Hinglish markers: respect Whisper ISO code if non-English fallback applies
        norm_whisper = normalise_lang_code(whisper_lang)
        if norm_whisper and norm_whisper != "en" and not ascii_words:
            return norm_whisper
        return "en"

    def transcribe_bytes(
        self,
        audio_bytes: bytes,
        *,
        filename: Optional[str] = None,
        content_type: Optional[str] = None,
        language_hint: Optional[str] = None,
    ) -> dict[str, Any]:
        """Transcribe uploaded audio bytes using the already-loaded singleton model."""
        if not audio_bytes:
            raise EmptyAudioError("Audio recording is empty. Please hold/tap mic and speak clearly.")

        if len(audio_bytes) > MAX_AUDIO_BYTES:
            raise UnsupportedAudioFormatError(
                f"Audio file is too large ({len(audio_bytes)} bytes). Maximum allowed size is 25 MB."
            )

        suffix = self._resolve_audio_extension(filename, content_type)

        if self._model is None or self._status != "ready":
            raise WhisperUnavailableError(
                self._error or "Speech transcription model is not ready. Please enter your command manually."
            )

        if len(audio_bytes) < 64:
            return {
                "status": "empty",
                "transcript": "",
                "detected_language": None,
                "raw_whisper_language": None,
                "language_probability": None,
                "duration_seconds": 0.0,
                "model": self._config.model_size,
                "error": "Recording was too short or unclear. Please try speaking again.",
            }

        # Auto-detect spoken language by default (Requirement 3 & 4)
        whisper_lang: Optional[str] = None
        if language_hint:
            hint_clean = language_hint.strip().lower()
            # Only force Whisper ISO language when caller explicitly passes a specific non-auto, non-hing code;
            # leave None for 'auto' and 'hing' so Whisper freely detects mixed Hindi-English speech.
            if hint_clean not in ("auto", "hing", "hinglish"):
                norm = normalise_lang_code(hint_clean)
                if norm and norm != "hing":
                    whisper_lang = "hi" if norm == "bho" else norm

        tmp_path: Optional[str] = None
        try:
            with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
                tmp.write(audio_bytes)
                tmp_path = tmp.name

            def _run_transcribe(lang_code: Optional[str]):
                return self._model.transcribe(
                    tmp_path,
                    language=lang_code,
                    task="transcribe",
                    beam_size=self._config.beam_size,
                    best_of=1,
                    temperature=0.0,
                    condition_on_previous_text=False,
                    without_timestamps=True,
                    vad_filter=self._config.vad_filter,
                    initial_prompt=self._config.initial_prompt,
                )

            segments, info = _run_transcribe(whisper_lang)
            raw_lang = getattr(info, "language", None)

            collected_texts: list[str] = []
            no_speech_probs: list[float] = []
            for seg in segments:
                txt = (getattr(seg, "text", "") or "").strip()
                if txt:
                    collected_texts.append(txt)
                nsp = getattr(seg, "no_speech_prob", None)
                if isinstance(nsp, (int, float)):
                    no_speech_probs.append(float(nsp))

            transcript = re.sub(r"\s+", " ", " ".join(collected_texts)).strip()

            # Whisper auto-detect on short Indian audio occasionally emits Arabic/Urdu script ('ur'/'ar'/'fa').
            # Re-run cleanly with Hindi ('hi') so Indian shop commands come out readable for the parser.
            if whisper_lang is None and (
                raw_lang in ("ur", "ar", "fa", "ps", "sd")
                or re.search(r"[\u0600-\u06FF]", transcript)
            ):
                segments_hi, info_hi = _run_transcribe("hi")
                hi_texts = [
                    (getattr(seg, "text", "") or "").strip()
                    for seg in segments_hi
                    if (getattr(seg, "text", "") or "").strip()
                ]
                hi_transcript = re.sub(r"\s+", " ", " ".join(hi_texts)).strip()
                if hi_transcript:
                    transcript = hi_transcript
                    info = info_hi
                    raw_lang = getattr(info_hi, "language", "hi")

            alnum_only = re.sub(r"[\W_]+", "", transcript)
            lang_prob = getattr(info, "language_probability", None)
            duration = getattr(info, "duration", None)

            all_likely_silence = (
                bool(no_speech_probs)
                and all(p > 0.85 for p in no_speech_probs)
                and len(alnum_only) < 6
            )

            if not alnum_only or all_likely_silence:
                return {
                    "status": "empty",
                    "transcript": "",
                    "detected_language": None,
                    "raw_whisper_language": raw_lang,
                    "language_probability": round(float(lang_prob), 4) if lang_prob is not None else None,
                    "duration_seconds": round(float(duration), 3) if duration is not None else None,
                    "model": self._config.model_size,
                    "error": "No clear speech detected in the recording. Please speak clearly or type your command.",
                }

            detected = self._classify_detected_language(
                transcript,
                raw_lang,
                preferred_language=language_hint,
            )

            return {
                "status": "ok",
                "transcript": transcript,
                "detected_language": detected,
                "raw_whisper_language": raw_lang,
                "language_probability": round(float(lang_prob), 4) if lang_prob is not None else None,
                "duration_seconds": round(float(duration), 3) if duration is not None else None,
                "model": self._config.model_size,
                "error": None,
            }
        finally:
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.unlink(tmp_path)
                except OSError:
                    pass


whisper_service = WhisperSTTService()
