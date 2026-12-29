import base64
import io
import wave
import pytest
from fastapi.testclient import TestClient
import app,voice,tts_adapter

@pytest.fixture
def local(monkeypatch,tmp_path):
    monkeypatch.setenv("KAAM_LOCAL","1")
    monkeypatch.delenv("RENDER",raising=False)
    monkeypatch.setenv("SARVAM_API_KEY","placeholder")
    monkeypatch.setenv("TTS_MODEL_NAME","placeholder")
    monkeypatch.setattr(voice,"CACHE",tmp_path)
    return TestClient(app.app,base_url="http://127.0.0.1:8000",client=("127.0.0.1",1234),headers={"Origin":"http://127.0.0.1:8000","X-Session":voice.TOKEN})

def test_local_single_page(local,monkeypatch):
    s=local.get('/').text
    assert all(k in s for k in [voice.TOKEN,'Compose','Stress tests','Feedback','Play announcement','Listener recall'])
    assert local.post('/render',json={},headers={'X-Session':'bad'}).status_code==403
    assert local.post('/render',json={},headers={'Origin':'https://example.org'}).status_code==403
    monkeypatch.setenv('RENDER','true')
    assert voice.TOKEN not in local.get('/').text
    assert local.get('/clip/long-02').status_code==403
    assert local.post('/render',json={}).status_code==403
    assert local.post('/api/boundary',json={'confirmed':True}).status_code==403

def test_voice_batch_and_cache(local,monkeypatch):
    calls=[]
    def fake(s,lang):
        calls.append((s,lang))
        buf=io.BytesIO()
        with wave.open(buf,'wb') as out:
            out.setparams((1,2,24000,0,'NONE','')); out.writeframes(bytes(480))
        return buf.getvalue(),{}
    monkeypatch.setattr(tts_adapter,'tts',fake)
    assert local.post('/render',json={'parts':['x'*501]}).status_code==400
    for expected in [2,0]:
        response=local.post('/render',json={'parts':['a'*480,'b'*21]})
        assert response.status_code==200,response.text
        result=response.json()
        assert result['calls']==expected
        with wave.open(io.BytesIO(base64.b64decode(result['audio']))) as w:
            assert w.getnframes()==5280
    assert calls==[('a'*480,voice.settings.lang()),('b'*21,voice.settings.lang())]

def test_raw_limit(local,monkeypatch):
    calls=[]
    def fake(s,lang):
        calls.append(len(s))
        return (b'clip',{}) if len(s)<=500 else (b'',{'status':400,'error':'private'})
    monkeypatch.setattr(tts_adapter,'tts',fake)
    assert local.post('/api/boundary',json={}).status_code==400
    r=local.post('/api/boundary',json={'confirmed':True})
    assert calls==[499,500,501]
    assert r.json()[-1]['status']=='HTTP 400' and 'private' not in r.text
