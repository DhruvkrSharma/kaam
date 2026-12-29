import pytest
@pytest.fixture(autouse=True)
def private_test_budget(monkeypatch,tmp_path):
    import settings
    monkeypatch.setattr(settings,'db',tmp_path/'budget.sqlite')
    for k,v in settings.defaults.items():monkeypatch.setenv(k,str(v))
