import pytest

@pytest.fixture(autouse=True)
def _no_real_speech_models(tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch):
    """Push to talk falls back to a speech model downloaded on this computer:
    tests never see the real models folder, or a developer's downloaded model
    would answer where the test expects an error. Tests that need one set
    FREEFALL_MODELS_DIR themselves."""
    monkeypatch.setenv("FREEFALL_MODELS_DIR", str(tmp_path_factory.mktemp("speech-models")))


@pytest.fixture(autouse=True)
def _acting_lock_per_test(tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch):
    """A live brain takes the acting lock (safety/acting.py): each test gets
    its own, never the one in the real home folder."""
    from freefall.safety import acting

    path = tmp_path_factory.mktemp("acting") / acting.FILE_NAME
    monkeypatch.setattr(acting, "lock_path", lambda: path)


@pytest.fixture(autouse=True)
def _no_installed_freefall_app(tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch):
    """`freefall doctor` looks for Freefall.app and its readiness.json: each test
    sees an empty home and no /Applications copy, never this computer's."""
    from freefall import app_status

    home = tmp_path_factory.mktemp("app-home")
    monkeypatch.setattr(app_status, "APP_PLACES", (home / "Applications/Freefall.app",))
    real_check = app_status.check
    monkeypatch.setattr(app_status, "check", lambda home_=None, now=None: real_check(home_ or home, now))
