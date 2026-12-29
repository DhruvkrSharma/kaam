import os, re, base64
def SarvamAI(**kwargs):
    from sarvamai import SarvamAI as Client
    return Client(**kwargs)



_sdk_client = None

def _get_client():
    global _sdk_client
    if _sdk_client is None:
        # DO NOT pass base_url or environment. Let the SDK default to api.sarvam.ai.
        _sdk_client = SarvamAI(
            api_subscription_key=os.environ["SARVAM_API_KEY"],
            timeout=int(os.getenv("TTS_TIMEOUT") or 90)
        )
    return _sdk_client

def tts(text, language_code=None):
    """Generate TTS. Returns (audio_bytes, meta)."""
    language_code = language_code or os.environ.get("TTS_LANG") or "en-IN"
    language_code = {"hi":"hi-IN","hinglish":"hi-IN","en":"en-IN"}.get(language_code,language_code)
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
        return b"", {"error": "Synthesis failed", "status": getattr(e,"status_code",None)}
