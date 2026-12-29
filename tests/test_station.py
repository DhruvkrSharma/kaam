"""Offline contract checks. All provider traffic is stubbed."""
import base64
import json

import pytest
from fastapi.testclient import TestClient

import app
import rehearsal
import settings
import station
import tts_adapter
import voice


@pytest.fixture
def station_client(monkeypatch, tmp_path):
    for key, value in dict(KAAM_LOCAL='1', RENDER='', SARVAM_API_KEY='test-only',
                           TTS_MODEL_ID='test-only', TTS_LANG='hi-IN').items():
        monkeypatch.setenv(key, value)
    monkeypatch.setattr(voice, 'CACHE', tmp_path)
    host = 'http://127.0.0.1:8000'
    return TestClient(app.app, base_url=host, client=('127.0.0.1', 4040),
                      headers={'Origin': host, 'X-Session': voice.TOKEN})


def test_access_before_spend(station_client, monkeypatch):
    monkeypatch.setattr(settings, 'reserve', lambda: pytest.fail('unexpected spend'))
    for headers in ({'Origin':'https://example.org'}, {'X-Session':'wrong'}):
        assert station_client.post('/qa/station', headers=headers).status_code == 403
    monkeypatch.setenv('RENDER','true')
    assert station_client.post('/qa/station').status_code == 403
    monkeypatch.delenv('RENDER')
    monkeypatch.delenv('SARVAM_API_KEY')
    assert station_client.post('/qa/station').status_code == 400


def test_blind_extraction_and_same_audio(station_client, monkeypatch):
    wav = (voice.ROOT/'practice/numbers-08.wav').read_bytes()
    phrase = 'Train 12951, platform 4, time 6:20'
    transcript = 'Train 12915, platform paanch'
    calls = []
    monkeypatch.setattr(station, 'announcement', lambda: (phrase,['12951','4','6:20']))
    monkeypatch.setattr(tts_adapter, 'tts', lambda s,l: (calls.append((s,l)) or wav, {}))
    def stt(audio, suffix, mime):
        assert audio == wav and suffix == '.wav' and mime == 'audio/wav'
        return transcript, 45
    monkeypatch.setattr(rehearsal,'transcribe',stt)
    def chat(url, **kwargs):
        messages = kwargs['json']['messages']
        assert messages[-1]['content'] == transcript
        assert '12951' not in json.dumps(messages)
        return station.httpx.Response(200, request=station.httpx.Request('POST',url),
            json={'choices':[{'message':{'content':'["12915",5,null]'}}]})
    monkeypatch.setattr(station.httpx,'post',chat)
    r = station_client.post('/qa/station')
    assert r.status_code == 200 and r.headers['cache-control']=='no-store'
    data = r.json()
    assert data['fields']==['12951','4','6:20'] and data['ai']==['12915','5',None]
    assert data['stt_ms']==45 and base64.b64decode(data['audio'])==wav
    assert calls==[(phrase,'hi-IN')] and 'test-only' not in r.text


def test_outage_is_not_a_loss(station_client,monkeypatch):
    wav = (voice.ROOT/'practice/numbers-08.wav').read_bytes()
    def fail(*args):
        raise ValueError('do not show private details')
    monkeypatch.setattr(tts_adapter,'tts',fail)
    response = station_client.post('/qa/station')
    assert response.status_code==502 and 'private details' not in response.text
    monkeypatch.setattr(tts_adapter,'tts',lambda *_:(wav,{}))
    monkeypatch.setattr(rehearsal,'transcribe',fail)
    result = station_client.post('/qa/station').json()
    assert result['unavailable']=='Transcription failed' and 'ai' not in result
    assert result['audio'] and 'private details' not in str(result)
    monkeypatch.setattr(rehearsal,'transcribe',lambda *_:('Train',10))
    monkeypatch.setattr(station,'interpret',fail)
    result = station_client.post('/qa/station').json()
    assert result['unavailable']=='Field extraction failed' and 'ai' not in result


def test_usage_limit_during_station(station_client,monkeypatch):
    wav=(voice.ROOT/'practice/numbers-08.wav').read_bytes()
    monkeypatch.setenv('MAX_TURNS_PER_HOUR','1')
    monkeypatch.setattr(tts_adapter,'tts',lambda *_:(wav,{}))
    result=station_client.post('/qa/station').json()
    assert result['unavailable']=='Local usage limit reached' and 'ai' not in result
    assert station_client.post('/qa/station').status_code==429
