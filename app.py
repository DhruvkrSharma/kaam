"""Kaam · Single-page announcement rehearsal and voice evaluation."""
import os
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI,Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
import settings
import voice
import rehearsal
import station  # register local station challenge before including the voice router

STATIC_DIR=Path(__file__).resolve().parent/'static'
load_dotenv(STATIC_DIR.parent/'.env')
app=FastAPI(title="Kaam",docs_url=None,redoc_url=None,openapi_url=None)
app.include_router(voice.router)
app.mount('/deck', StaticFiles(directory=STATIC_DIR / 'deck'), name='deck')

@app.get('/health')
def health():
    return {'ok':True}

@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    """Serve frontend."""
    private = voice.local(request)
    page = (STATIC_DIR / 'index.html').read_text(encoding='utf-8')
    page = page.replace('__PUBLIC_CONFIG__','null')
    page = page.replace('__LOCAL_TOKEN__',voice.TOKEN if private else '')
    page = page.replace('__CLIPS__','yes' if private and all((voice.EVAL / 'audio' / ('numbers-'+n+'.wav')).exists() for n in ('02','05','06','08')) else 'no')
    page = page.replace('__KEY_READY__', 'yes' if private and os.getenv('SARVAM_API_KEY','').strip() else 'no')
    page = page.replace('__MODEL_READY__', 'yes' if private and (os.getenv('TTS_MODEL_ID') or os.getenv('TTS_MODEL_NAME','')).strip() else 'no')
    page = page.replace('__CAN_RENDER__','yes' if private and voice.configured() else 'no')
    page=page.replace('__TEXT_CAP__', str(settings.number('MAX_TEXT_CHARS') if private else 500))
    language = settings.lang() if private else 'en-IN'
    page = page.replace('__GAME_LANG__', language if language in ('hi-IN','en-IN') else 'other')
    return HTMLResponse(page,headers={'Cache-Control':'no-store','X-Frame-Options':'DENY'})



@app.get('/practice/{case}')
def practice(case:str):
    from fastapi import HTTPException
    from fastapi.responses import FileResponse
    if case not in {'numbers-08','numbers-06','numbers-05','numbers-02'}:
        raise HTTPException(404)
    return FileResponse(STATIC_DIR.parent/'practice'/(case+'.wav'),media_type='audio/wav')
