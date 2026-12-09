import pytest


@pytest.fixture(autouse=True)
def _no_real_claude(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)  # tests never reach the real API
