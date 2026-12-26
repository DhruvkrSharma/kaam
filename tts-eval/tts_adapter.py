import os, re, base64
from sarvamai import SarvamAI

MODEL_ID = os.environ["TTS_MODEL_ID"]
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
    client = _get_client()
    
    # Pick a speaker based on language if not explicitly set
    speaker = os.environ.get("TTS_SPEAKER")
    if not speaker:
        speaker = "aparna_hi_customer" if language_code == "hi-IN" else "aparna_en_companion"

    try:
        resp = client.text_to_speech.convert(
            text=text,
            language_code=language_code,
            model=MODEL_ID,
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
