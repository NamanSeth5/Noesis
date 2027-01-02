"""Keep tests independent of the developer's credentials and live Gemini service."""

import pytest


def pytest_configure(config):
    import dotenv

    patch = pytest.MonkeyPatch()
    config.add_cleanup(patch.undo)
    patch.setattr(dotenv, "load_dotenv", lambda *args, **kwargs: False)
    for name in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "GOOGLE_APPLICATION_CREDENTIALS"):
        patch.delenv(name, raising=False)


@pytest.fixture(autouse=True)
def block_live_gemini(monkeypatch):
    from google import genai

    def offline(*args, **kwargs):
        pytest.fail("Use a fake Gemini client in tests.")

    monkeypatch.setattr(genai, "Client", offline)
