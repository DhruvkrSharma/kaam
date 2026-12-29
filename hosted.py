"""Public player. No private lab routes, arbitrary prompts or file uploads."""
from collections import deque
import math
import os
import threading
import time

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from release import (Builder, GATE, LOCKS, ROOT, STATIONS, Throttled,
                     public_headers, public_html)


class Window:
    """Bounded rolling 60 second window. Only accepted attempts consume space."""
    def __init__(self, total, per_peer=None, clock=time.monotonic):
        self.total = total
        self.per_peer = per_peer
        self.clock = clock
        self.events = deque()
        self.lock = threading.Lock()

    def admit(self, peer=None):
        with self.lock:
            now = self.clock()
            while self.events and self.events[0][0] <= now - 60:
                self.events.popleft()
            blocked = []
            if len(self.events) >= self.total:
                blocked.append(self.events[0][0])
            if self.per_peer:
                same = [t for t, addr in self.events if addr == peer]
                if len(same) >= self.per_peer:
                    blocked.append(same[0])
            if blocked:
                raise Throttled(max(1, math.ceil(max(blocked) + 60 - now)))
            self.events.append((now, peer))


class PublicBuilder(Builder):
    def __init__(self, key, **kwargs):
        super().__init__(key, **kwargs)
        self.paid = Window(24)

    def post(self, endpoint, **kwargs):
        # This runs only on a cache miss, before a potential billable attempt.
        self.paid.admit()
        return super().post(endpoint, **kwargs)


app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
builder = PublicBuilder(os.environ['SARVAM_PUBLIC_KEY'])
media = Window(120, per_peer=20)
page = public_html(STATIONS, hosted=True)
headers = public_headers(page)
app.mount('/deck', StaticFiles(directory=ROOT/'static/deck'), name='deck')


@app.middleware('http')
async def protect(request: Request, call_next):
    response = await call_next(request)
    response.headers.update(headers)
    if response.status_code >= 400:
        response.headers['Cache-Control'] = 'no-store'
    return response


@app.get('/health')
def health():
    return {'ok': True}


@app.get('/', response_class=HTMLResponse)
def index():
    return HTMLResponse(page, headers={'Cache-Control': 'no-store'})


@app.get('/media/{name}.json')
def track(name: str, request: Request):
    if name not in LOCKS:
        raise HTTPException(404, 'Unknown track.')
    try:
        # Never read a client-supplied forwarded IP. Proxy peers may share a quota.
        media.admit(request.client.host if request.client else 'unknown')
        if not GATE.acquire(blocking=False):
            raise Throttled(2)
        try:
            row = builder.track(name)
        finally:
            GATE.release()
    except Throttled as exc:
        raise HTTPException(429, 'Busy. Retry shortly.',
                            headers={'Retry-After': str(exc.wait)}) from None
    except Exception:
        raise HTTPException(503, 'Audio unavailable. Please retry later.') from None
    return row
