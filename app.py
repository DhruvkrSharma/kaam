"""FastAPI application for Kaam."""
import collections
import os
import tempfile
import time
import uuid
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

import agent
import sarvam
from errors import ParseError, Upstream

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(title="Kaam - Voice Task Agent")

# In-memory storage
SESS = {}  # session_id -> {"tasks": [...]}
HITS = collections.defaultdict(list)
DAY = {"date": None, "n": 0}

# Config
MAXN = int(os.getenv("MAX_TURNS_PER_HOUR", "20"))
CAP = int(os.getenv("DAILY_TURN_CAP", "300"))
MAXB = int(os.getenv("MAX_AUDIO_BYTES", "2000000"))
MAXC = int(os.getenv("MAX_TEXT_CHARS", "500"))


def today_ist() -> str:
    """Get today's date in IST."""
    return datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat()


def gate(req: Request) -> str:
    """Rate limiting and session management."""
    sid = req.cookies.get("kaam_sid") or uuid.uuid4().hex
    now = time.time()
    ip = req.client.host if req.client else "unknown"

    # Per-IP hourly limit
    HITS[ip] = [t for t in HITS[ip] if now - t < 3600]
    if len(HITS[ip]) >= MAXN:
        raise HTTPException(429, "Too many requests. Try again in a bit.")

    # Global daily cap
    today = today_ist()
    if DAY["date"] != today:
        DAY.update(date=today, n=0)
    if DAY["n"] >= CAP:
        raise HTTPException(503, "Daily limit reached. Try tomorrow.")

    HITS[ip].append(now)
    DAY["n"] += 1
    SESS.setdefault(sid, {"tasks": []})
    return sid


def finish(sid: str, payload: dict) -> JSONResponse:
    """Return response with session cookie."""
    r = JSONResponse(payload)
    r.set_cookie("kaam_sid", sid, httponly=True, samesite="lax")
    return r


def run_turn(sid: str, text: str, version: str, stt_ms: int = 0) -> JSONResponse:
    """Execute agent and return results."""
    t0 = time.perf_counter()
    try:
        calls, store, msgs, ms, usage = agent.run_agent(
            text, version, today_ist(), SESS[sid]["tasks"], sarvam.chat
        )
    except ParseError as e:
        print(f"[turn] ParseError text={text!r} version={version} err={e}", flush=True)
        raise HTTPException(422, "Couldn't understand that request.")
    except Upstream as e:
        print(f"[turn] Upstream error text={text!r} version={version} err={e}", flush=True)
        raise HTTPException(503, "Service is busy. Please retry.")

    SESS[sid]["tasks"] = store
    return finish(
        sid,
        {
            "transcript": text,
            "calls": calls,
            "tasks": store,
            "messages": msgs,
            "telemetry": {
                "stt_ms": stt_ms,
                "model_ms": ms,
                "total_ms": stt_ms + int((time.perf_counter() - t0) * 1000),
            },
            "usage": usage,
        },
    )


@app.get("/health")
def health():
    """Health check endpoint."""
    return {"ok": True, "today": today_ist(), "used_today": DAY["n"]}


@app.get("/", response_class=HTMLResponse)
def index():
    """Serve frontend."""
    return HTMLResponse(content=(STATIC_DIR / "index.html").read_text(encoding="utf-8"))


@app.post("/turn")
def turn(
    req: Request,
    text: str = Form(...),
    version: str = Form("v2"),
):
    """Handle text input."""
    sid = gate(req)
    if len(text) > MAXC:
        raise HTTPException(413, "Message too long.")
    if not text.strip():
        raise HTTPException(422, "Empty message.")
    return run_turn(sid, text, version)


@app.post("/turn/audio")
def turn_audio(
    req: Request,
    file: UploadFile = File(...),
    language_code: str = Form("hi-IN"),
    mode: str = Form(""),
    version: str = Form("v2"),
):
    """Handle audio input."""
    sid = gate(req)
    blob = file.file.read()
    if len(blob) > MAXB:
        raise HTTPException(413, "Clip too long.")

    mime = (file.content_type or "audio/webm").split(";")[0].strip()
    ext = sarvam.EXT.get(mime, ".webm")

    with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
        tmp.write(blob)
        tmp_path = tmp.name

    try:
        try:
            tr, stt_ms, raw = sarvam.stt(tmp_path, language_code, mode or None, mime)
        except Upstream as e:
            print(f"[audio] Upstream STT error mime={mime} bytes={len(blob)} lang={language_code} mode={mode!r} err={e}", flush=True)
            raise HTTPException(503, "Service is busy. Please retry.")

        print(f"[audio] STT ok mime={mime} bytes={len(blob)} lang={language_code} mode={mode!r} stt_ms={stt_ms} transcript={tr!r} keys={list(raw.keys()) if isinstance(raw, dict) else type(raw).__name__}", flush=True)
        if not tr.strip():
            raise HTTPException(422, "Didn't catch that — try again.")

        return run_turn(sid, tr, version, stt_ms)
    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)


# Mount static files
STATIC_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("PORT", "8000"))
    uvicorn.run(app, host="0.0.0.0", port=port)
