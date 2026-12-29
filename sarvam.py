"""Sarvam API client for STT."""
import os
import time
import httpx
from dotenv import load_dotenv
from errors import Upstream

load_dotenv()

# Mime type to file extension mapping
EXT = {
    "audio/webm": ".webm",
    "audio/mp4": ".mp4",
    "audio/ogg": ".ogg",
    "audio/wav": ".wav",
    "audio/x-wav": ".wav",
    "audio/mpeg": ".mp3",
}


def _client_config() -> tuple[str, dict[str, str]]:
    """Return base URL and auth headers, raising Upstream if API key is missing."""
    base = os.environ.get("SARVAM_BASE_URL", "https://api.sarvam.ai").rstrip("/")
    api_key = os.environ.get("SARVAM_API_KEY", "").strip()
    if not api_key:
        raise Upstream("SARVAM_API_KEY is not configured")
    return base, {"api-subscription-key": api_key}


def stt(path: str, language_code: str = "hi-IN", mode: str = None, mime: str = None):
    """
    Transcribe audio file using Sarvam STT.
    Returns (transcript, latency_ms, raw_response)
    """
    base, headers = _client_config()
    stt_path = os.environ.get("STT_PATH", "/speech-to-text")
    mime = (mime or "audio/wav").split(";")[0].strip()
    ext = EXT.get(mime, ".wav")

    form = {
        "model": os.environ.get("STT_MODEL", "saaras:v4"),
        "language_code": language_code,
    }
    if mode:
        form["mode"] = mode  # "translit" for Hinglish → Roman

    t0 = time.perf_counter()
    try:
        with open(path, "rb") as f:
            r = httpx.post(
                base + stt_path,
                headers=headers,
                files={"file": ("clip" + ext, f, mime)},
                data=form,
                timeout=15.0,
            )
    except httpx.HTTPError as e:
        raise Upstream(f"STT transport: {e}") from e

    if r.status_code >= 400:
        raise Upstream(f"STT {r.status_code}: {r.text[:400]}")

    try:
        j = r.json()
    except ValueError as e:
        raise Upstream(f"STT non-JSON: {r.text[:200]}") from e

    return j.get("transcript", ""), int((time.perf_counter() - t0) * 1000), j


