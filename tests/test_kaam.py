"""Public practice and deployment tests."""
from fastapi.testclient import TestClient
from app import app
import voice

def test_practice():
    c=TestClient(app)
    assert c.get('/health').json()['ok']
    s=c.get('/').text
    assert voice.TOKEN not in s and 'WhatsApp' not in s and 'Which platform?' in s
    for case in ['02','05','06','08']:
        assert c.get('/practice/numbers-'+case).content.startswith(b'RIFF')
    assert c.get('/practice/long-02').status_code==404
    assert c.get('/clip/numbers-08').status_code==403
    assert c.post('/turn').status_code==404
    assert c.get('/.env').status_code==404
