# qtsocle/app.py
"""
Démarrage et fermeture d'une application.

    def main() -> int:
        return app.run(MainWindow, lambda window: MainController(window, data_dir),
                       name="MonAppli", version=__version__, icon=ROOT / "icon.ico",
                       log_file=data_dir / "erreurs.log")

run() crée l'application Qt, applique le thème, construit la fenêtre puis le contrôleur,
et détruit le tout dans l'ordre en sortie.
"""
import datetime
import os
import pathlib
import sys
import traceback

from PyQt6 import QtCore, QtGui, QtWidgets

from . import theme

# Essai de démarrage : l'application se ferme seule peu après son ouverture (code de
# retour 0 si tout s'est bien passé). Sert à vérifier un exécutable sans le manipuler.
ENV_SMOKE_TEST = "QTSOCLE_SMOKE_TEST"
SMOKE_DELAY_MS = 500


def _interactive() -> bool:
    """Faux pendant les tests (sans écran) et les essais de démarrage."""
    app = QtWidgets.QApplication.instance()
    return (app is not None and app.platformName() != "offscreen"
            and not os.environ.get(ENV_SMOKE_TEST))


def install_excepthook(name: str, log_file=None) -> None:
    """
    Erreurs non prévues : écrites dans log_file et signalées dans une boîte de dialogue.
    Un exécutable sans console les perdrait sinon en silence.
    """

    def hook(exc_type, exc, tb):
        text = "".join(traceback.format_exception(exc_type, exc, tb))
        if sys.stderr is not None:
            sys.stderr.write(text)
        detail = ""
        if log_file is not None:
            try:
                path = pathlib.Path(log_file)
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open("a", encoding="utf-8") as stream:
                    stream.write(f"--- {datetime.datetime.now():%Y-%m-%d %H:%M:%S}\n{text}\n")
                detail = f"\n\nDétail enregistré dans :\n{path}"
            except OSError:
                pass
        if _interactive():
            QtWidgets.QMessageBox.critical(None, name, f"Erreur inattendue : {exc}{detail}")

    sys.excepthook = hook


def destroy(*windows) -> None:
    """
    Ferme et détruit des fenêtres tant que l'application Qt existe. Laissée au
    ramasse-miettes de Python, leur destruction se fait dans un ordre quelconque et peut
    planter en sortie.
    """
    for window in windows:
        window.close()
        window.deleteLater()
    QtWidgets.QApplication.sendPostedEvents(None, QtCore.QEvent.Type.DeferredDelete)
    QtWidgets.QApplication.processEvents()


def run(make_window, make_controller, *, name: str, version: str = "", icon=None,
        dark_mode: bool = False, extra_qss: str = theme.ITEM_VIEW_QSS, log_file=None,
        argv=None) -> int:
    """
    Lance l'application et renvoie son code de retour.

    make_window()            -> fenêtre principale
    make_controller(window)  -> contrôleur (gardé en vie jusqu'à la fermeture)
    Le thème appliqué ici est celui de Windows (ou sombre si dark_mode) ; le contrôleur
    le remplace par celui des réglages avec theme.apply().
    """
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(
        sys.argv if argv is None else argv)
    app.setApplicationName(name)
    app.setApplicationVersion(version)
    if icon is not None:
        app.setWindowIcon(QtGui.QIcon(str(icon)))
    install_excepthook(name, log_file)
    theme.apply(app, dark_mode, extra_qss=extra_qss)

    window = make_window()
    controller = make_controller(window)
    window.show()
    if os.environ.get(ENV_SMOKE_TEST):
        QtCore.QTimer.singleShot(SMOKE_DELAY_MS, app.quit)
    code = app.exec()
    # la fenêtre (et ses vues, modèles, graphes), puis le contrôleur
    destroy(window)
    del controller, window
    return code
