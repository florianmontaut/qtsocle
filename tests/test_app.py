import sys

import pytest
from PyQt6 import QtCore, QtWidgets

from qtsocle import app


@pytest.fixture
def smoke(monkeypatch):
    monkeypatch.setenv(app.ENV_SMOKE_TEST, "1")
    monkeypatch.setattr(app, "SMOKE_DELAY_MS", 0)
    saved = sys.excepthook
    yield
    sys.excepthook = saved


def test_run_construit_puis_detruit_dans_l_ordre(qapp, smoke):
    events = []

    class Window(QtWidgets.QMainWindow):
        def closeEvent(self, event):
            events.append("fermeture")
            super().closeEvent(event)

    class Controller(QtCore.QObject):
        def __init__(self, window):
            super().__init__()
            self.window = window
            window.destroyed.connect(self.on_destroyed)
            events.append("contrôleur")

        def on_destroyed(self):
            events.append("fenêtre détruite")

    code = app.run(Window, Controller, name="Essai", version="1.2.3")
    assert code == 0
    assert qapp.applicationName() == "Essai"
    assert qapp.applicationVersion() == "1.2.3"
    # la fenêtre est fermée puis détruite pendant que le contrôleur existe encore
    assert events == ["contrôleur", "fermeture", "fenêtre détruite"]
    assert not [w for w in qapp.topLevelWidgets() if isinstance(w, Window)]


def test_erreur_inattendue_journalisee(qapp, smoke, tmp_path, capsys):
    log_file = tmp_path / "donnees" / "erreurs.log"
    app.install_excepthook("Essai", log_file)
    try:
        raise RuntimeError("capteur débranché")
    except RuntimeError:
        sys.excepthook(*sys.exc_info())
    text = log_file.read_text(encoding="utf-8")
    assert "RuntimeError: capteur débranché" in text
    assert "test_app.py" in text
    assert "capteur débranché" in capsys.readouterr().err
