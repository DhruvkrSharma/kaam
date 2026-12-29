"""Local-only voice operations shared by the Kaam FastAPI app."""
from pathlib import Path
import settings
import base64,hashlib,io,json,os,re,secrets,sys,time,wave,threading
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from urllib.parse import urlsplit
from typing import Optional
ROOT=Path(__file__).resolve().parent
EVAL=ROOT/'tts-eval'
sys.path.insert(0,str(EVAL))
CACHE=ROOT/'.private'
TOKEN=secrets.token_hex(24)
lock=threading.Lock()
router=APIRouter()
def local(req):
    return (os.getenv('KAAM_LOCAL')=='1' and not os.getenv('RENDER')
            and req.client and req.client.host in ('127.0.0.1','::1')
            and req.url.hostname in ('localhost','127.0.0.1','::1'))
def authorize(req):
    if not local(req) or req.headers.get('x-session')!=TOKEN:
        raise HTTPException(403,'Local access only.')
    if req.method=='POST' and req.headers.get('origin')!=str(req.base_url).rstrip('/'):
        raise HTTPException(403,'Open the app in the same local browser.')
def configured():
    return bool(os.getenv('SARVAM_API_KEY','').strip() and (os.getenv('TTS_MODEL_ID') or os.getenv('TTS_MODEL_NAME','')).strip())
def audio_info(blob):
    with wave.open(io.BytesIO(blob)) as w:
        if w.getcomptype()!='NONE' or w.getnframes()<1:raise ValueError()
        return w.getparams()[:3],w.readframes(w.getnframes())
def join(parts):
    if len(parts)==1:
        audio_info(parts[0]);return parts[0]
    target=io.BytesIO()
    with wave.open(target,'wb') as out:
        for i,blob in enumerate(parts):
            fmt,pcm=audio_info(blob)
            if not i:
                base=fmt;out.setparams((*fmt,0,'NONE',''))
            if fmt!=base:raise ValueError()
            if i:out.writeframes(b'\0'*(fmt[0]*fmt[1]*(fmt[2]//5)))
            out.writeframes(pcm)
    return target.getvalue()
def synth(parts,refresh=False):
    if not isinstance(parts,list) or not 1<=len(parts)<=6 or any(not isinstance(s,str) or not s.strip() or len(s)>min(500,settings.number('MAX_TEXT_CHARS')) for s in parts):
        raise ValueError('Expected 1–6 nonempty chunks, check the configured character limit (at most 500).')
    if not (EVAL/'tts_adapter.py').is_file():raise ValueError('Missing local adapter.')
    if not configured():
        raise ValueError('Configure the existing local Kaam .env with key and TTS model first.')
    from tts_adapter import tts
    CACHE.mkdir(exist_ok=True)
    blobs=[];calls=0;times=[]
    for s in parts:
        key=hashlib.sha256(json.dumps([os.getenv('TTS_MODEL_ID') or os.getenv('TTS_MODEL_NAME'),os.getenv('TTS_SPEAKER'),settings.lang(),s]).encode()).hexdigest()
        f=CACHE/(key+'.wav')
        if f.exists() and not refresh:blob=f.read_bytes()
        else:
            start=time.perf_counter()
            settings.reserve()
            blob,meta=tts(s,settings.lang())
            calls+=1
            times.append(round((time.perf_counter()-start)*1000))
            if not blob or meta.get('error'):
                status = meta.get('status')
                if status not in (400, 401, 403, 422, 429, 500, 502, 503):
                    status = None
                help_text = {
                    401: 'Check SARVAM_API_KEY and restart Kaam.',
                    403: 'Check access to the configured voice model.',
                    429: 'Sarvam rate limit reached. Try again later.',
                    400: 'Check the model, language and speaker combination.',
                    422: 'Check the model, language and speaker combination.',
                }.get(status, 'Check your connection and model access, then retry.')
                tag = f' (HTTP {status})' if status else ''
                raise ValueError(f'Synthesis failed{tag}. {help_text}')
            audio_info(blob)
            f.write_bytes(blob)
        blobs.append(blob)
    return dict(audio=base64.b64encode(join(blobs)).decode(),calls=calls,times=times)

@router.get('/clip/{clip_id}')
def original(clip_id:str,request:Request):
    authorize(request)
    if not re.fullmatch(r'[a-z0-9-]{1,60}',clip_id):raise HTTPException(404)
    path=EVAL/'audio'/(clip_id+'.wav')
    if not path.is_file():raise HTTPException(404)
    return FileResponse(path,media_type='audio/wav',headers={'Cache-Control':'no-store'})
@router.post('/render')
def render(request:Request,body:dict):
    authorize(request)
    try:
        with lock:result=synth(body.get('parts'),body.get('refresh') is True)
        return JSONResponse(result,headers={'Cache-Control':'no-store'})
    except HTTPException as e:
        return JSONResponse({'error':e.detail},status_code=e.status_code)
    except Exception as ex:
        msg=str(ex)
        if not msg.startswith(('Configure ','Synthesis failed','Expected 1','Missing local')):
            msg='Could not render. Check local SDK, credentials and preview access.'
        return JSONResponse({'error':msg},status_code=400)
@router.post('/api/boundary')
def boundary(request:Request,body:dict):
    authorize(request)
    if body.get('confirmed') is not True or not configured():
        raise HTTPException(400,'Configure the local model and confirm the three calls.')
    import tts_adapter
    settings.reserve()
    results=[]
    with lock:
        for n in (499,500,501):
            text=('Kal meeting ke baad mujhe summary bhejna. '*14)[:490]+' Code = '+'123'[:n-498]
            start=time.monotonic()
            try:
                audio,meta=tts_adapter.tts(text,settings.lang())
                code=meta.get('status')
                status='Audio returned' if audio else ('HTTP '+str(code) if type(code)==int else 'Error · status unknown')
            except Exception:status='Adapter unavailable'
            results.append(dict(chars=len(text),status=status,ms=round((time.monotonic()-start)*1000)))
            if status in ('HTTP 401','HTTP 403','HTTP 429','Adapter unavailable'):break
    return results
