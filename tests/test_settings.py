import pytest
from fastapi import HTTPException
import settings

@pytest.mark.parametrize("key",['MAX_TURNS_PER_HOUR','DAILY_TURN_CAP'])
def test_caps(tmp_path,monkeypatch,key):
    monkeypatch.setattr(settings,'db',tmp_path/'db')
    monkeypatch.setenv(key,'1')
    settings.reserve()
    with pytest.raises(HTTPException) as e:settings.reserve()
    assert e.value.status_code==429 and key in e.value.detail

def test_config(monkeypatch):
    monkeypatch.setenv('TTS_LANG','en')
    assert settings.lang()=='en-IN'
    monkeypatch.setenv('PORT','99999')
    with pytest.raises(ValueError):settings.number('PORT')
