"""Station end-to-end check. Run python tests/browser_station.py with Playwright + Chromium installed."""
import os
from pathlib import Path
import socket
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from time import sleep
from unittest.mock import patch

import uvicorn
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import app
import voice
import tts_adapter
import settings


def run():
    with TemporaryDirectory() as tmp, socket.socket() as sock, sync_playwright() as pw:
        voice.CACHE = Path(tmp)
        settings.db = Path(tmp)/'usage.db'
        sock.bind(('127.0.0.1', 0))
        url = 'http://127.0.0.1:'+str(sock.getsockname()[1])
        server = uvicorn.Server(uvicorn.Config(app.app, log_level='error'))
        thread = Thread(target=server.run, kwargs={'sockets': [sock]}, daemon=True)
        thread.start()
        for _ in range(200):
            if server.started:
                break
            sleep(.02)
        assert server.started
        browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None,
                                     args=['--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream'])
        errors, calls = [], []
        page = browser.new_page(viewport={'width':1280,'height':800}, reduced_motion='reduce')
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.set_default_timeout(8000)
        def snap(name):
            if os.getenv('DECK_SHOTS'):
                page.screenshot(path=os.environ['DECK_SHOTS']+'/'+name+'.png', full_page=True)
        def fake(text,lang):
            calls.append((text,lang))
            return (ROOT/'practice/numbers-08.wav').read_bytes(),{}
        def play(i):
            click('#listen'+str(i))
            page.wait_for_function("i=>document.getElementById('track'+i).duration>0",arg=i)
            page.evaluate("i=>document.getElementById('track'+i).playbackRate=12",i)
            page.wait_for_function("i=>document.getElementById('track'+i).ended",arg=i)
        def sizes():
            for width in (320,390,768,1024,1280):
                page.set_viewport_size({'width':width,'height':800})
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"),width
        def answer():
            for i,value in enumerate(['१२९५१','4','0620']):
                page.fill('#field'+str(i),value)
            click('#stSubmit')
        import station
        import rehearsal
        click=page.click
        page.goto(url,wait_until='networkidle')
        assert 'Human vs AI' in page.text_content('#stationMode')
        snap('home')
        click('#stationMode')
        sizes()
        assert 'SARVAM_API_KEY' in page.text_content('.liveHint')
        snap('station')
        assert page.is_disabled('#stSubmit')
        play(0)
        answer()
        assert 'Solo score' in page.text_content('#tear') and '3/3' in page.text_content('#tear')
        assert page.evaluate("notes.at(-1).type")=='Station solo'
        click('#stExit')
        os.environ.update(SARVAM_API_KEY='stub', TTS_MODEL_NAME='stub', TTS_LANG='hi-IN')
        with patch.object(tts_adapter,'tts',fake), patch.object(station,'announcement',lambda:('Train 12951 platform 4 at 6:20',['12951','4','6:20'])), patch.object(rehearsal,'transcribe',lambda *_:('Train 12915 platform 4 at 6:20',100)), patch.object(station,'interpret',lambda _:['12915','4','6:20']):
            page.reload(wait_until='networkidle')
            snap('liveHome')
            click('#tools summary')
            click('#aiMenu')
            assert not calls
            play(0)
            snap('ready')
            assert '12951' not in page.inner_text('#app')
            play(0)
            assert len(calls)==1
            answer()
            assert 'You win' in page.text_content('#tear')
            assert 'AI 2/3' in page.text_content('#tear')
            assert page.evaluate("notes.at(-1).aiScore")=='2/3'
            sizes()
            snap('score')
            page.set_viewport_size({'width':390,'height':844})
            snap('mobile')
            click('#stSwap')
            play(1)
            assert page.is_disabled('[data-vote=A]')
            play(0)
            assert len(calls)==3 and calls[-1]!=calls[-2]
            click('[data-vote=B]')
            assert page.evaluate('notes.at(-1).vote')=='B'
            assert 'Written code' in page.text_content('#tear')
            snap('votes')
            sizes()
            click('#stLog')
            with page.expect_download() as download:
                click('#exportNow')
            content=download.value.path().read_text()
            assert 'Blind voice battle' in content and 'Human vs AI' in content and 'base64' not in content
            click('#vault')
            click('#stationMode')
            with patch.object(tts_adapter,'tts',lambda *_:(b'',{'error':'failure'})):
                click('#listen0')
                page.wait_for_selector('#stPractice:visible')
                click('#stPractice')
                assert 'Station practice' in page.text_content('#app')
            def visit(mode):
                click('#tools summary')
                click('#'+mode)
            visit('home')
            assert page.input_value('#recallSource')=='saved'
            page.select_option('#recallSource', 'sarvam')
            before=len(calls)
            assert page.input_value('#recallSource')=='sarvam'
            assert 'Sarvam' in page.text_content('#origin')
            # Speed up actual WAV playback without skipping decoding or simulation.
            page.evaluate("""() => {
              const native = AudioContext.prototype.createBufferSource;
              AudioContext.prototype.createBufferSource = function(){
                const source=native.call(this); source.playbackRate.value=16; return source;
              };
            }""")
            def hear():
                click('#play')
                page.wait_for_selector('#check:enabled')
                assert 'Sarvam TTS' in page.text_content('#origin')
            for n in ['08','06','05','02']:
                click('[data-scenario="numbers-'+n+'"]')
                hear()
                assert calls[-1][1]=='hi-IN'
                if n=='08':
                    snap('recallLive')
                    hear()
                    click('[data-room="1"]')
                    hear()
                    assert len(calls)==before+1
                click('#check')
                assert page.evaluate("notes.at(-1).originalWER")=='Unavailable'
                assert 'Sarvam TTS' in page.evaluate('notes.at(-1).source')
            assert len(calls)==before+4
            visit('write')
            click('#trainTest')
            click('#render')
            page.wait_for_selector('#audioB:visible')
            assert 'Sarvam' in page.text_content('#statusA')
            assert not page.locator('#listen, #attach, #see').count()
            assert not errors,errors
            print('PASS: all four Recall scenarios, replay, PA reuse, Compose, no archive and AI navigation.')
            page.once('dialog',lambda dialog:dialog.accept())
            page.reload(wait_until='networkidle')
            visit('home')
            assert page.input_value('#recallSource')=='sarvam'
            requests=[]
            page.on('request',lambda req: requests.append(req.url))
            with patch.object(tts_adapter,'tts',lambda *_:(b'',{'error':'failure','status':429})):
                click('#play')
                page.wait_for_function("document.getElementById('origin').textContent==='Sarvam unavailable'")
                assert '429' in page.text_content('#error')
                assert not any('/practice/' in url for url in requests)
            hear()
            assert not errors,errors
            print('PASS: live failure stays visible without practice fallback, then retry succeeds.')
        browser.close()
        server.should_exit=True
        thread.join(3)
        print('PASS: solo, same-clip AI stub, replay, scoring, blind vote, export, fallback and responsive layouts.')


if __name__=='__main__':
    with patch.dict(os.environ, KAAM_LOCAL='1', RENDER='', SARVAM_API_KEY='', TTS_MODEL_ID='',
                    TTS_MODEL_NAME='', MAX_TEXT_CHARS='500', MAX_TURNS_PER_HOUR='30', DAILY_TURN_CAP='300'):
        run()
