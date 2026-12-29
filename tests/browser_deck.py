"""Optional end-to-end check. Run python tests/browser_deck.py with Playwright + Chromium installed."""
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
        def choose(right=True):
            page.wait_for_selector('[data-guess]:enabled')
            value = page.evaluate('game.cases[game.i].a')
            page.locator('[data-guess]'+(('' if right else ':not(')+'[data-guess="'+value+'"]'+('' if right else ')'))).first.click()
        def fast():
            page.wait_for_function("document.querySelector('#vplayer')?.duration > 0")
            page.evaluate("document.querySelector('#vplayer').playbackRate=8")
        click = page.click
        def fake(text, lang):
            calls.append((text, lang))
            return (ROOT/'practice/numbers-08.wav').read_bytes(), {}
        with patch.object(tts_adapter, 'tts', fake):
            page.goto(url,wait_until='networkidle')
            click('#muteSfx')
            assert page.get_attribute('#muteSfx','aria-pressed')=='true'
            click('#flip')
            click('#begin')
            page.wait_for_selector('#waveform i')
            snap('playing')
            click('#vplay')
            assert page.eval_on_selector('#vplayer','a=>a.paused')
            click('#vslow')
            click('#vplay')
            fast()
            choose(False)
            snap('retry')
            choose()
            for _ in range(2):
                click('#vnext')
                fast()
                choose()
            click('#vnext')
            assert page.evaluate('game.score[0]') == 2
            assert not calls
            click('#reviewVault')
            page.fill('[data-vnote="0"]','Heard a different digit')
            assert page.evaluate("game.rows[0].observation")=='Heard a different digit'
            with page.expect_download() as file:
                click('#downloadVault')
            assert 'Heard a different digit' in file.value.path().read_text()
            snap('ending')
            click('#backStart')
            os.environ.update(SARVAM_API_KEY='fake-local',TTS_MODEL_NAME='stub',TTS_LANG='hi-IN')
            page.reload(wait_until='networkidle')
            assert 'Sarvam live' in page.text_content('#source')
            assert not calls
            page.set_viewport_size({'width':390,'height':844})
            click('#duel')
            for n in range(3):
                fast()
                if n==0:
                    page.wait_for_selector('[data-guess]:enabled')
                    snap('playingMobile')
                    click('#vplay')
                    fast()
                choose()
                assert not page.is_visible('#answers')
                click('#vnext')
                choose(False)
                click('#vnext')
            assert page.evaluate('game.score')==[3,0]
            assert len(calls)==3 and all(x[1]=='hi-IN' for x in calls)
            click('#backStart')
            click('#makeTape')
            page.fill('#letter','Fictional prize')
            page.uncheck('#freshClues')
            click('#speakTape')
            click('#acceptTape')
            for n in range(3):
                fast()
                choose()
                click('#vnext')
            assert page.is_visible('#reward') and len(calls)==4
            assert 'Fictional prize' not in page.evaluate('JSON.stringify(notes)')
            click('#backStart')
            click('#source')
            click('#fromLive')
            with patch.object(tts_adapter,'tts',lambda *_: (b'',{'status':429,'error':'test'})):
                click('#begin')
                page.wait_for_selector('#offline:visible')
                assert '429' in page.inner_text('#vstatus')
                click('#offline')
                fast()
                choose()
                click('#exit')
            for name in ['home','desk','write','listen','lab','report']:
                click('#tools summary')
                click('#'+name)
                assert page.locator('nav button.active').get_attribute('id')==name
                click('#vault')
            click('#makeTape')
            click('#recordTape')
            page.get_by_role('button', name='Stop recording').wait_for()
            sleep(.6)
            click('#recordTape')
            page.wait_for_selector('#seal:visible')
            click('#seal')
            click('#acceptTape')
            fast()
            choose()
            click('#exit')
            assert len(calls)==4
            click('#source')
            click('#fromLive')
            click('#begin')
            fast()
            choose(False)
            click('#valt')
            fast()
            choose()
            assert len(calls)==6 and calls[-1][0] != calls[-2][0]
            click('#exit')
            for width in [320,360,390,768,820,1024,1366]:
                page.set_viewport_size({'width':width,'height':800})
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'), width
            assert not errors, errors
        browser.close()
        server.should_exit=True
        thread.join(3)
        print('PASS: practice, live TTS stub, replay, retry, duel, message, export, error recovery and lab navigation.')


if __name__=='__main__':
    with patch.dict(os.environ, KAAM_LOCAL='1', RENDER='', SARVAM_API_KEY='', TTS_MODEL_ID='',
                    TTS_MODEL_NAME='', MAX_TEXT_CHARS='500', MAX_TURNS_PER_HOUR='30', DAILY_TURN_CAP='300'):
        run()
