"""Browser checks against isolated static output built with placeholder API responses."""
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from functools import partial
from playwright.sync_api import sync_playwright
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import release
from test_release import Fixture


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*_): pass

    def end_headers(self):
        rules = (Path(self.directory)/'_headers').read_text(encoding='utf-8')
        for rule in rules.splitlines()[1:]:
            name, value = rule.strip().split(': ', 1)
            self.send_header(name, value)
        super().end_headers()


def run():
    with TemporaryDirectory() as tmp, sync_playwright() as pw:
        out=Path(tmp)/'site'
        fixture=Fixture(Path(tmp)/'cache')
        if os.getenv('TEST_GEMMA_ONLY'):
            original=fixture.extract
            def only_gemma(text,model):
                if model=='sarvam-105b':
                    raise ValueError('No usable text')
                return original(text,model)
            fixture.extract=only_gemma
            for name in release.LOCKS:
                fixture.track(name)
            fixture=release.Builder('',fixture.cache,cached_only=True)
        release.export(fixture,out,release.STATIONS)
        server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(out)))
        Thread(target=server.serve_forever,daemon=True).start()
        b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None)
        page=b.new_page(viewport={'width':1280,'height':850})
        errors=[]
        page.on('console',lambda msg:errors.append(msg.text) if 'content security policy' in msg.text.lower() else None)
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('response',lambda r:errors.append(str(r.status)+' '+r.url) if r.status>=400 else None)
        page.set_default_timeout(7000)
        def snap(name):
            if os.getenv('DECK_SHOTS'):
                page.screenshot(path=os.environ['DECK_SHOTS']+'/release-'+name+'.png',full_page=True)
        click=page.click
        def fast(id):
            page.wait_for_function("id=>document.getElementById(id)?.duration>0",arg=id)
            page.evaluate("id=>document.getElementById(id).playbackRate=14",id)
            page.wait_for_function("id=>document.getElementById(id).ended",arg=id)
        page.goto('http://127.0.0.1:'+str(server.server_port), wait_until='networkidle')
        print(errors,flush=True)
        snap('home')
        click('#begin')
        for i in range(3):
            fast('vplayer')
            page.locator('[data-guess]').first.wait_for()
            v=page.evaluate('game.cases[game.i].a')
            page.locator('[data-guess]').filter(has_text=v).first.click()
            click('#vnext')
        click('#ending')
        fast('reward')
        click('#passOn')
        assert page.locator('#stationLanguage option').count()==10
        snap('station')
        click('#listen0')
        fast('track0')
        for i,v in enumerate(['१२५४८','७','८:२५']): page.fill('#field'+str(i),v)
        click('#stSubmit')
        assert 'You 3/3' in page.text_content('.duelScore')
        click('.audit summary')
        assert 'Prism' in page.text_content('.audit') and 'Gemma 4' in page.text_content('#tear')
        if os.getenv('TEST_GEMMA_ONLY'):
            assert 'Gemma 4' in page.text_content('.duelScore')
            assert 'Sarvam 105B' not in page.text_content('#tear')
        snap('result')
        assert page.is_visible('#copyRound')
        link_page=b.new_page()
        link_page.goto(page.url+'?station=ml-IN')
        assert link_page.input_value('#stationLanguage')=='ml-IN'
        assert not link_page.locator('.duelScore').count()
        link_page.close()
        click('#stNext')
        assert page.input_value('#stationLanguage')=='bn-IN'
        page.select_option('#stationLanguage','ta-IN')
        page.set_viewport_size({'width':375,'height':820})
        click('#listen0')
        fast('track0')
        snap('mobile')
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        click('#stSwap')
        for i in '01':
            click('#listen'+i)
            fast('track'+i)
        click('[data-vote=A]')
        click('#stExit')
        click('#tools summary')
        assert not page.is_visible('#desk') and not page.locator('#listen').count()
        click('#home')
        click('#play')
        page.wait_for_selector('#check:enabled',timeout=12000)
        assert 'Bulbul' in page.text_content('#origin')
        assert not errors,errors
        b.close()
        server.shutdown()
        print('PASS: static export, game, blind battle, ten languages, model comparison, Recall, mobile.')
if __name__=='__main__':run()
