import pytest


@pytest.fixture(autouse=True)
def block_live_gemini(monkeypatch):
    attempts = []

    def forbidden(*args, **kwargs):
        attempts.append(True)
        raise AssertionError("Replace the Gemini call with a test double")

    monkeypatch.setattr("app01.utils.call_gemini", forbidden)
    yield
    assert not attempts, "A test attempted a live Gemini boundary call"
