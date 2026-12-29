from fastapi.testclient import TestClient
import pytest
import app,voice,rehearsal as q
from pathlib import Path

@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("KAAM_LOCAL","1")
    monkeypatch.delenv("RENDER",raising=False)
    monkeypatch.setenv("SARVAM_API_KEY","placeholder")
    monkeypatch.setenv("TTS_MODEL_NAME","placeholder")
    return TestClient(app.app,base_url="http://127.0.0.1:8000",client=("127.0.0.1",1234),headers={"Origin":"http://127.0.0.1:8000","X-Session":voice.TOKEN})

@pytest.mark.parametrize('v,w,status', [('05:00','05:00','Value preserved'),('03:00','03:00','Caller value mismatch'),('05:00','03:00','Reply value mismatch'),(None,None,'Clarification requested'),('05:00',None,'Reply unclear')])
def test_pipeline(client,monkeypatch,v,w,status):
    seq=iter([v,w])
    calls=[]
    def predict(kind,text):
        calls.append(text)
        return next(seq)
    monkeypatch.setattr(q,'extract',predict)
    monkeypatch.setattr(q.tts_adapter,'tts',lambda *a:((voice.ROOT/'practice/numbers-08.wav').read_bytes(),{}))
    monkeypatch.setattr(q,'transcribe',lambda *a:('independent transcript',8))
    obj=client.post('/qa/run',json=dict(text='utterance',target='05:00',kind='callback')).json()
    assert calls==['utterance','independent transcript']
    assert obj['result']==status and obj['audio']

def test_rejected_and_failed(client,monkeypatch):
    assert client.post('/qa/run',json={'kind':'callback','text':'t','target':'78:91'}).status_code==422
    def fail(*a):raise RuntimeError('private credentials')
    monkeypatch.setattr(q,'extract',fail)
    result=client.post('/qa/run',json=dict(kind='code',text='test',target='0004'))
    assert 'private credentials' not in result.text and result.json()['result']=='Incomplete'
    monkeypatch.setenv('RENDER','true')
    assert client.post('/qa/run',json={}).status_code==403

def test_microphone(client,monkeypatch):
    def check(path,*a):
        assert Path(path).read_bytes()==b'placeholder'
        return 'test sentence',22,{}
    monkeypatch.setattr(q.sarvam,'stt',check)
    r=client.post('/qa/hear',files={'file':('sample.webm',b'placeholder','audio/webm')})
    assert r.json()=={'text':'test sentence','ms':22}

def test_custom_limits(client,monkeypatch):
    monkeypatch.setenv('MAX_AUDIO_BYTES','3')
    monkeypatch.setenv('MAX_TEXT_CHARS','4')
    assert client.post('/qa/hear',files={'file':('x.webm',b'1234','audio/webm')}).status_code==422
    assert client.post('/qa/run',json=dict(kind='code',text='12345',target='12345')).status_code==422
    assert 'maxlength="4"' in client.get('/').text
