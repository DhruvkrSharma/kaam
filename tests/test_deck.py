"""The game shell is public. Synthesis and access details are not."""
import base64
from fastapi.testclient import TestClient
import pytest
import app
import tts_adapter
import voice


@pytest.fixture
def deck(monkeypatch, tmp_path):
    monkeypatch.setenv('KAAM_LOCAL', '1')
    monkeypatch.delenv('RENDER', raising=False)
    monkeypatch.setenv('SARVAM_API_KEY', 'secret-for-unit-test')
    monkeypatch.setenv('TTS_MODEL_NAME', 'authorized-test-model')
    monkeypatch.delenv('TTS_MODEL_ID', raising=False)
    monkeypatch.setattr(voice, 'CACHE', tmp_path)
    host = 'http://127.0.0.1:8000'
    return TestClient(app.app, base_url=host, client=('127.0.0.1', 4321),
                      headers={'Origin': host, 'X-Session': voice.TOKEN})


def test_deck_source(deck, monkeypatch):
    monkeypatch.setenv('TTS_LANG', 'hi')
    html = deck.get('/').text
    assert 'data-language="hi-IN"' in html and voice.TOKEN in html
    assert 'secret-for-unit-test' not in html and 'authorized-test-model' not in html
    assert deck.get('/deck/game.js').is_success
    assert deck.get('/deck/tape.js').is_success
    monkeypatch.setenv('RENDER', 'true')
    assert voice.TOKEN not in deck.get('/').text
    assert deck.post('/render', json={'parts': ['test']}).status_code == 403


def test_live_render_and_replay(deck, monkeypatch):
    calls = []
    wav = (app.STATIC_DIR.parent/'practice'/'numbers-08.wav').read_bytes()

    def fake(text, language):
        calls.append((text, language))
        return wav, {}

    monkeypatch.setenv('TTS_LANG', 'en-IN')
    monkeypatch.setattr(tts_adapter, 'tts', fake)
    for refresh, count in [(True, 1), (False, 0), (True, 1)]:
        r = deck.post('/render', json={'parts': ['Gate 4'], 'refresh': refresh}).json()
        assert r['calls'] == len(r['times']) == count
        assert base64.b64decode(r['audio']) == wav
    assert calls == [('Gate 4', 'en-IN')] * 2


def test_upstream_error_does_not_leak_credentials(deck, monkeypatch):
    monkeypatch.setattr(tts_adapter, 'tts', lambda *_:
                        (b'', {'status': 401, 'error': 'private request body'}))
    r = deck.post('/render', json={'parts': ['Gate 4'], 'refresh': True})
    assert r.status_code == 400 and 'HTTP 401' in r.text
    assert 'private request body' not in r.text


def test_game_through_sdk_without_network(deck, monkeypatch):
    """Exercise the pinned SDK, stopping at the outgoing HTTP request."""
    import json
    import httpx
    from sarvamai import SarvamAI
    wav = (app.STATIC_DIR.parent/'practice'/'numbers-08.wav').read_bytes()
    sent = []

    def handle(request):
        sent.append(json.loads(request.content))
        return httpx.Response(200, json={'request_id': 'fixture', 'audios': [base64.b64encode(wav).decode()]})

    monkeypatch.setenv('TTS_LANG', 'hi-IN')
    monkeypatch.setenv('TTS_SPEAKER', 'test-speaker')
    monkeypatch.setattr(tts_adapter, '_sdk_client', None)
    with httpx.Client(transport=httpx.MockTransport(handle)) as transport:
        monkeypatch.setattr(tts_adapter, 'SarvamAI', lambda **kw: SarvamAI(httpx_client=transport, **kw))
        payload = {'parts':['Gate 4 par milna.'], 'refresh':True}
        r = deck.post('/render', json=payload)
    assert r.status_code == 200, r.text[:200]
    assert len(sent) == 1
    assert sent[0]['text'] == payload['parts'][0]
    assert sent[0]['language_code'] == 'hi-IN'
    assert sent[0]['speaker'] == 'test-speaker'
    assert sent[0]['model'] == 'authorized-test-model'
    assert sent[0]['output_audio_codec'] == 'wav'
    assert base64.b64decode(r.json()['audio']) == wav
