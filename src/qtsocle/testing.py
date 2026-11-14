# qtsocle/testing.py
"""
Outils des tests d'interface, lancés sans écran.

    tests/conftest.py :   from qtsocle import testing ; testing.offscreen()
    dans un test :        testing.get_app() ... testing.dispose(ctrl.view)
"""
import os

from PyQt6 import QtWidgets

from .app import destroy

_app = None


def offscreen() -> None:
    """À appeler avant la création de l'application Qt (conftest.py)."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def get_app() -> QtWidgets.QApplication:
    """Application Qt unique des tests (référence gardée : sinon elle est détruite)."""
    global _app
    if _app is None:
        _app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    return _app


def dispose(*windows) -> None:
    """Ferme et détruit les fenêtres d'un test (sinon elles s'accumulent)."""
    destroy(*windows)


def process_events() -> None:
    QtWidgets.QApplication.processEvents()
