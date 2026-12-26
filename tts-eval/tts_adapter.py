import os, re, base64
from sarvamai import SarvamAI

TIMEOUT = int(os.environ.get("TTS_TIMEOUT", "90"))

_sdk_client = None

def _get_client():
    global _sdk_client
    if _sdk_client is None:
        # DO NOT pass base_url or environment. Let the SDK default to api.sarvam.ai.
        _sdk_client = SarvamAI(
            api_subscription_key=os.environ["SARVAM_API_KEY"],
            timeout=TIMEOUT
        )
    return _sdk_client

def tts(text, language_code="en-IN"):
    """Generate TTS. Returns (audio_bytes, meta)."""
    # Read at call time so importing this module (tests, tooling) needs no secrets.
    model = os.environ.get("TTS_MODEL_ID") or os.environ.get("TTS_MODEL_NAME")
    if not model:
        return b"", {"error": "Set TTS_MODEL_NAME (or TTS_MODEL_ID)"}
    if not os.environ.get("SARVAM_API_KEY"):
        return b"", {"error": "Set SARVAM_API_KEY"}
    client = _get_client()
    
    # Pick a speaker based on language if not explicitly set
    speaker = os.environ.get("TTS_SPEAKER")
    if not speaker:
        speaker = "aparna_hi_customer" if language_code == "hi-IN" else "aparna_en_companion"

    try:
        resp = client.text_to_speech.convert(
            text=text,
            language_code=language_code,
            model=model,
            speaker=speaker,
            speech_sample_rate=24000,
            output_audio_codec="wav",
        )
        
        audio = b""
        if hasattr(resp, "audios") and resp.audios:
            audio = base64.b64decode(resp.audios[0])
        
        meta = {
            "format": "wav",
            "request_id": getattr(resp, "request_id", None),
            "warnings": getattr(resp, "warnings", []),
        }
        return audio, meta
    except Exception as e:
        return b"", {"error": str(e)[:200]}
