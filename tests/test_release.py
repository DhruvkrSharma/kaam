"""Exercise public hosting and static export without using credits or private audio."""
import base64
import importlib
import json
import sys
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
import release


class Fixture(release.Builder):
    def __init__(self, folder):
        super().__init__('offline-example-key',folder)
        self.sent=[]

    def post(self, endpoint, **kwargs):
        self.sent.append((endpoint,kwargs))
        if endpoint=='/text-to-speech':
            assert kwargs['json']['model']=='bulbul:v3'
            audio=(release.ROOT/'practice/numbers-08.wav').read_bytes()
            return {'audios':[base64.b64encode(audio).decode()]}
        if endpoint=='/speech-to-text':
            assert kwargs['data']['model']=='saaras:v4'
            assert kwargs['files']['file'][1].startswith(b'RIFF')
            return {'transcript':'Station test transcript'}
        if endpoint=='/v2/chat/completions':
            assert kwargs['json']['messages'][-1]['content']=='Station test transcript'
            return {'choices':[{'message':{'content':'{"train":"12548","platform":7,"time":"08:25"}'}}]}
        if endpoint=='/v2/systemone':
            return {'answers':{'repeat':{'noul':0.27}}}
        if endpoint=='/translate':
            return {'translated_text':'Sample translation'}
        raise AssertionError(endpoint)


def test_export(tmp_path):
    fake=Fixture(tmp_path/'cache')
    out=tmp_path/'site'
    assert len(release.export(fake,out,release.STATIONS))==10
    html=(out/'index.html').read_text()
    assert 'id="listen"' not in html and 'id="attach"' not in html
    assert 'const edition={' in html and '__LOCAL_TOKEN__' not in html
    assert all(fake.key.encode() not in f.read_bytes() for f in out.rglob('*') if f.is_file())
    assert all(f.suffix not in ('.env','.py','.sqlite','.wav') for f in out.rglob('*'))
    assert set(x.stem for x in (out/'media').glob('*.json'))==set(release.LOCKS)
    first=json.loads((out/'media/hi-IN.json').read_text())
    assert first['ai']==first['gemma']==['12548','7','8:25']
    assert first['repeat']==0.27 and first['translation']=='Sample translation'
    assert first['transcript']=='Station test transcript'
    assert {args['json']['model'] for path,args in fake.sent if path=='/v2/chat/completions'}=={'gemma4','sarvam-105b'}
    calls=len(fake.sent)
    assert fake.track('hi-IN')==first and len(fake.sent)==calls
    assert all(mode in set(row['json']['language_code'] for kind,row in fake.sent if kind=='/text-to-speech') for mode in release.STATIONS)


def test_only_catalog_routes(tmp_path,monkeypatch):
    monkeypatch.setenv('SARVAM_PUBLIC_KEY','fixture-no-real-secret')
    import hosted
    fake=Fixture(tmp_path)
    monkeypatch.setattr(hosted,'builder',fake)
    c=TestClient(hosted.app)
    assert c.get('/health').json()=={'ok':True}
    assert c.get('/media/arbitrary.json').status_code==404
    for path in ['/render','/qa/hear','/qa/station','/api/boundary','/qa/run']:
        assert c.post(path,json={'text':'private'}).status_code==404
    assert c.get('/.env').status_code==404 and c.get('/clip/numbers-08').status_code==404
    assert c.get('/').status_code==200 and c.get('/deck/festival.js').status_code==200
    assert not fake.sent
    assert c.get('/media/hi-IN.json').json()['fields']==['12548','7','8:25']
    assert len(fake.sent)==6
    assert c.get('/media/hi-IN.json').status_code==200 and len(fake.sent)==6


def test_partial_results(tmp_path,monkeypatch):
    import pytest
    fake=Fixture(tmp_path)
    monkeypatch.setattr(fake,'extract',lambda *_:1/0)
    result=fake.track('mr-IN')
    assert 'ai' not in result and 'gemma' not in result and result['unavailable']
    with pytest.raises(ValueError,match='No complete'):
        release.export(fake,tmp_path/'site',['mr-IN'])
    assert not (tmp_path/'site/index.html').exists()


def test_recover_without_105b(tmp_path, monkeypatch, capsys):
    fake=Fixture(tmp_path/'cache')
    post=fake.post
    def no_content(endpoint,**kwargs):
        if kwargs.get('json',{}).get('model')=='sarvam-105b':
            assert kwargs['json']['response_format']['type']=='json_schema'
            return {'choices':[{'message':{'content':None},'finish_reason':'length'}]}
        return post(endpoint,**kwargs)
    monkeypatch.setattr(fake,'post',no_content)
    for name in release.LOCKS:
        fake.failures.clear()  # The fixture uses a single identical transcript for all languages.
        row=fake.track(name)
        if name in release.STATIONS:
            assert row['opponent']=='Gemma 4'
            assert row['missing']==['Sarvam 105B (token limit reached)']
            assert 'gemma' not in row and row['ai']==['12548','7','8:25']
    offline=release.Builder('',fake.cache,cached_only=True)
    requested=[]
    monkeypatch.setattr(offline,'post',lambda *a,**k:requested.append(a))
    output=tmp_path/'public'
    assert len(release.export(offline,output,release.STATIONS))==10
    assert requested==[]
    products=capsys.readouterr().out.split('Successful products:')[-1]
    assert 'Sarvam 105B' not in products and 'Token Factory (Gemma 4)' in products
    for name in release.STATIONS:
        row=json.loads((output/'media'/(name+'.json')).read_text(encoding='utf-8'))
        assert row['opponent']=='Gemma 4'
    blank=Fixture(tmp_path/'empty')
    blank.retry_105b=True
    import pytest
    with pytest.raises(FileNotFoundError):
        blank.track('hi-IN')
    assert not blank.sent
    restored=Fixture(fake.cache)
    restored.retry_105b=True
    assert restored.track('hi-IN')['opponent']=='Sarvam 105B'
    assert len(restored.sent)==1 and restored.sent[0][1]['json']['model']=='sarvam-105b'


def test_input_formats():
    import pytest
    assert release.decode_fields('{"train":"१२५४८","platform":"७","time":"०८२५"}')==['12548','7','8:25']
    for invalid in ('[null,null,null]','["train","4","7:25"]','[1,2,"7:77"]'):
        with pytest.raises(ValueError):
            release.decode_fields(invalid)


def test_rate_limits_and_retry(tmp_path, monkeypatch):
    monkeypatch.setenv('SARVAM_PUBLIC_KEY','fake-offline-key')
    import hosted
    now=[0.0]
    monkeypatch.setattr(hosted,'media',hosted.Window(3,per_peer=2,clock=lambda:now[0]))
    fake=Fixture(tmp_path)
    monkeypatch.setattr(hosted,'builder',fake)
    client=TestClient(hosted.app,client=('127.0.0.1',41000))
    other=TestClient(hosted.app,client=('127.0.0.2',41001))
    path='/media/code.json'
    assert client.get(path).status_code==200
    assert client.get(path).status_code==200
    now[0]=10.5
    blocked=client.get(path,headers={'X-Forwarded-For':'192.0.2.10'})
    assert blocked.status_code==429 and blocked.headers['retry-after']=='50'
    assert blocked.headers['cache-control']=='no-store'
    assert other.get(path).status_code==200
    assert other.get(path).status_code==429
    assert len(fake.sent)==1
    assert client.get('/health').status_code==200
    now[0]=60.1
    assert client.get(path).status_code==200
    assert len(fake.sent)==1


def test_upstream_window_and_cache(tmp_path,monkeypatch):
    monkeypatch.setenv('SARVAM_PUBLIC_KEY','fake-offline-key')
    import hosted
    now=[0.0]
    paid=hosted.PublicBuilder('fake-offline-key',cache=tmp_path/'paid')
    paid.paid=hosted.Window(1,clock=lambda:now[0])
    fake=Fixture(tmp_path/'fake')
    def offline(url,**kwargs):
        payload=fake.post(url.removeprefix(release.API),**kwargs)
        return release.httpx.Response(200,json=payload,request=release.httpx.Request('POST',url))
    monkeypatch.setattr(release.httpx,'post',offline)
    monkeypatch.setattr(hosted,'builder',paid)
    monkeypatch.setattr(hosted,'media',hosted.Window(120,20))
    client=TestClient(hosted.app)
    path='/media/code.json'
    assert client.get(path).status_code==200
    assert client.get(path).status_code==200
    assert len(fake.sent)==1 and paid.remaining==79
    blocked=client.get('/media/hi-IN.json')
    assert blocked.status_code==429 and len(fake.sent)==1
    now[0]=61
    # One TTS is admitted, and the STT call must be throttled even inside optional work.
    assert client.get('/media/hi-IN.json').status_code==429
    assert paid.remaining==78 and len(fake.sent)==2
    assert client.get(path).status_code==200


def test_public_headers(tmp_path,monkeypatch):
    monkeypatch.setenv('SARVAM_PUBLIC_KEY','fake-offline-key')
    import hosted
    client=TestClient(hosted.app)
    page=client.get('/')
    assert page.headers['x-frame-options']=='DENY'
    assert page.headers['x-content-type-options']=='nosniff'
    assert 'microphone=()' in page.headers['permissions-policy']
    assert 'frame-ancestors' in page.headers['content-security-policy']
    assert page.headers['content-security-policy'].count('sha256-')==2
    out=tmp_path/'site'
    release.export(Fixture(tmp_path/'cache'),out,['hi-IN'])
    headers=(out/'_headers').read_text().splitlines()
    assert headers[0]=='/*'
    assert dict(line.strip().split(': ',1) for line in headers[1:])==release.public_headers(
        (out/'index.html').read_text(encoding='utf-8'))

