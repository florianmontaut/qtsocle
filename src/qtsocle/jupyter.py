# qtsocle/jupyter.py
"""
JupyterLab dans la fenêtre de l'application : un serveur Jupyter local, privé, lancé en
tâche de fond, affiché dans une vue web.

    # main.py : importer ce module AVANT app.run (QtWebEngine doit être chargé avant la
    # création de l'application Qt)
    from qtsocle import jupyter

    # contrôleur
    self.server = jupyter.JupyterServer(data_dir, root_dir=data_dir / "calculs",
                                        python=options["python_jupyter"] or None)
    self.server.ready.connect(window.jupyter.open)
    self.server.failed.connect(lambda msg: window.statusBar().showMessage(msg))
    window.closing.connect(self.server.stop)
    self.server.start()
    ...
    window.jupyter.set_dark(theme.is_dark(options["dark_mode"]))

Confidentialité (tout reste sur le poste) :
    - serveur lié à 127.0.0.1 uniquement : invisible depuis le réseau ;
    - jeton aléatoire à chaque lancement, transmis par la variable d'environnement
      JUPYTER_TOKEN (pas dans la ligne de commande, lisible dans la liste des processus) ;
    - nouvelles, recherche de mises à jour et gestionnaire d'extensions (PyPI) coupés ;
    - configuration et fichiers d'exécution de Jupyter dans le dossier de données de
      l'application (<data_dir>/jupyter), indépendants de la configuration Jupyter du
      poste ; dossier d'exécution effacé à l'arrêt ;
    - vue web sans cache ni cookies sur disque (profil « off the record ») ; les liens vers
      d'autres sites s'ouvrent dans le navigateur du poste.
Un notebook exécute du code avec les droits de l'utilisateur : comme un script Python.

JupyterLab n'est pas embarqué dans l'exécutable (trop lourd, fragile avec PyInstaller) :
depuis un exécutable, `python` désigne l'interpréteur d'un environnement où il est
installé (option de l'application). Dépendance de la vue : `pip install qtsocle[jupyter]`
(PyQt6-WebEngine, de même version que PyQt6).
"""
import json
import pathlib
import secrets
import shutil
import socket
import sys
import urllib.error
import urllib.request

from PyQt6 import QtCore, QtGui, QtWebEngineCore, QtWebEngineWidgets, QtWidgets

from . import paths

# extensions de l'interface JupyterLab désactivées : elles contactent Internet
DISABLED_EXTENSIONS = (
    "@jupyterlab/apputils-extension:announcements",     # nouvelles, mises à jour
    "@jupyterlab/extensionmanager-extension",            # recherche d'extensions sur PyPI
)

THEME_LIGHT = "JupyterLab Light"
THEME_DARK = "JupyterLab Dark"

# délais (ms)
POLL_MS = 200
START_TIMEOUT_MS = 60_000
STOP_TIMEOUT_MS = 5_000


def free_port() -> int:
    """Port TCP libre sur la boucle locale."""
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def server_config(port: int, root_dir) -> dict:
    """Réglages du serveur (jupyter_server_config.json)."""
    return {
        "ServerApp": {
            "ip": "127.0.0.1",
            "port": port,
            "port_retries": 0,               # port imposé : pas de repli silencieux
            "open_browser": False,
            "allow_remote_access": False,
            "root_dir": str(root_dir),
        },
        "LabApp": {
            "news_url": None,
            "check_for_updates_class":
                "jupyterlab.handlers.announcements.NeverCheckForUpdate",
            "extension_manager": "readonly",
            "expose_app_in_browser": True,   # window.jupyterapp : changement de thème
        },
    }


def page_config() -> dict:
    """Extensions désactivées (labconfig/page_config.json)."""
    return {"disabledExtensions": {name: True for name in DISABLED_EXTENSIONS}}


def write_config(config_dir, port: int, root_dir) -> None:
    """Écrit la configuration privée de Jupyter (réécrite à chaque lancement)."""
    config_dir = pathlib.Path(config_dir)
    (config_dir / "labconfig").mkdir(parents=True, exist_ok=True)
    (config_dir / "jupyter_server_config.json").write_text(
        json.dumps(server_config(port, root_dir), indent=2), encoding="utf-8")
    (config_dir / "labconfig" / "page_config.json").write_text(
        json.dumps(page_config(), indent=2), encoding="utf-8")


def default_python() -> str:
    """
    Interpréteur qui lance JupyterLab : celui de l'application depuis ses sources. Un
    exécutable n'en a pas : l'application doit en donner un.
    """
    if paths.is_frozen():
        raise ValueError("Depuis l'exécutable, indiquer l'interpréteur Python où "
                         "JupyterLab est installé (option de l'application).")
    return sys.executable


class JupyterServer(QtCore.QObject):
    """
    Serveur JupyterLab local lancé en tâche de fond.

    ready(url)   émis quand le serveur répond : url à ouvrir, jeton compris
    failed(msg)  serveur arrêté avant d'être prêt, ou trop long à démarrer
    """
    ready = QtCore.pyqtSignal(QtCore.QUrl)
    failed = QtCore.pyqtSignal(str)

    def __init__(self, data_dir, root_dir=None, python=None, parent=None):
        super().__init__(parent)
        base = pathlib.Path(data_dir) / "jupyter"
        self.root_dir = pathlib.Path(root_dir) if root_dir else base / "notebooks"
        self.config_dir = base / "config"
        self.python = python
        self.port = 0
        self.token = ""
        self.runtime_dir = None
        self.url = None
        self._log = []
        self._stopping = False          # arrêt demandé : pas de signal failed
        self._process = QtCore.QProcess(self)
        self._process.setProcessChannelMode(QtCore.QProcess.ProcessChannelMode.MergedChannels)
        self._process.readyReadStandardOutput.connect(self._read_output)
        self._process.finished.connect(self._finished)
        self._process.errorOccurred.connect(self._error)
        self._poll = QtCore.QTimer(self, interval=POLL_MS)
        self._poll.timeout.connect(self._check_ready)
        self._timeout = QtCore.QTimer(self, singleShot=True, interval=START_TIMEOUT_MS)
        self._timeout.timeout.connect(self._start_timeout)

    # --- état

    def is_running(self) -> bool:
        return self._process.state() != QtCore.QProcess.ProcessState.NotRunning

    def is_ready(self) -> bool:
        return self.url is not None

    def log(self) -> str:
        """Dernières lignes écrites par le serveur (diagnostic)."""
        return "".join(self._log)

    # --- démarrage

    def environment(self) -> QtCore.QProcessEnvironment:
        env = QtCore.QProcessEnvironment.systemEnvironment()
        env.insert("JUPYTER_TOKEN", self.token)
        env.insert("JUPYTER_CONFIG_DIR", str(self.config_dir))
        env.insert("JUPYTER_RUNTIME_DIR", str(self.runtime_dir))
        env.insert("JUPYTER_PLATFORM_DIRS", "1")
        # une configuration Jupyter imposée par le poste ne doit pas s'ajouter à la nôtre
        env.remove("JUPYTER_CONFIG_PATH")
        return env

    def start(self) -> None:
        """Lance le serveur ; ready ou failed sera émis."""
        if self.is_running():
            return
        python = self.python or default_python()
        self.port = free_port()
        self.token = secrets.token_hex(24)
        self.url = None
        self._log = []
        self.runtime_dir = self.config_dir.parent / "runtime" / secrets.token_hex(4)
        self.runtime_dir.mkdir(parents=True, exist_ok=True)
        self.root_dir.mkdir(parents=True, exist_ok=True)
        write_config(self.config_dir, self.port, self.root_dir)
        self._process.setProcessEnvironment(self.environment())
        self._process.setWorkingDirectory(str(self.root_dir))
        self._process.start(python, ["-m", "jupyterlab"])
        self._poll.start()
        self._timeout.start()

    def _read_output(self):
        text = bytes(self._process.readAllStandardOutput()).decode("utf-8", "replace")
        self._log = (self._log + [text])[-50:]

    def _check_ready(self):
        # le serveur écrit jpserver-<pid>.json quand il écoute
        if self.runtime_dir is None or not any(self.runtime_dir.glob("jpserver-*.json")):
            return
        self._poll.stop()
        self._timeout.stop()
        self.url = QtCore.QUrl(f"http://127.0.0.1:{self.port}/lab?token={self.token}")
        self.ready.emit(self.url)

    def _start_timeout(self):
        self._poll.stop()
        self.stop()
        self.failed.emit("JupyterLab ne répond pas : démarrage abandonné.")

    def _error(self, error):
        # interpréteur introuvable : Qt n'émet pas finished
        if error != QtCore.QProcess.ProcessError.FailedToStart:
            return
        self._poll.stop()
        self._timeout.stop()
        self._clean_runtime()
        self.failed.emit(f"JupyterLab ne démarre pas : interpréteur introuvable "
                         f"({self._process.program()}).")

    def _finished(self, code, _status):
        self._poll.stop()
        self._timeout.stop()
        was_ready, self.url = self.url is not None, None
        self._clean_runtime()
        if not was_ready and not self._stopping:
            last = self.log().strip().splitlines()[-1:] or [f"code {code}"]
            self.failed.emit(f"JupyterLab ne démarre pas : {last[0]}")

    # --- arrêt

    def stop(self) -> None:
        """
        Arrêt propre : demande d'arrêt au serveur, qui ferme ses noyaux de calcul (tués
        avec lui, ils resteraient ouverts sous Windows), puis arrêt forcé au besoin.
        """
        if not self.is_running():
            self._clean_runtime()
            return
        self._stopping = True
        try:
            if self.port:
                request = urllib.request.Request(
                    f"http://127.0.0.1:{self.port}/api/shutdown", method="POST",
                    headers={"Authorization": f"token {self.token}"})
                urllib.request.urlopen(request, timeout=2).close()
        except (urllib.error.URLError, OSError):
            pass
        if not self._process.waitForFinished(STOP_TIMEOUT_MS):
            self._process.kill()
            self._process.waitForFinished(STOP_TIMEOUT_MS)
        self._stopping = False
        self._clean_runtime()

    def _clean_runtime(self):
        if self.runtime_dir is not None:
            shutil.rmtree(self.runtime_dir, ignore_errors=True)


class _Page(QtWebEngineCore.QWebEnginePage):
    """Page Jupyter : les liens vers un autre site s'ouvrent dans le navigateur du poste."""

    def __init__(self, profile, view):
        super().__init__(profile, view)
        self._view = view

    def _is_local(self, url: QtCore.QUrl) -> bool:
        origin = self._view.origin()
        return origin is not None and (url.host(), url.port()) == origin

    def acceptNavigationRequest(self, url, nav_type, is_main_frame):
        if not is_main_frame or url.scheme() not in ("http", "https") or self._is_local(url):
            return super().acceptNavigationRequest(url, nav_type, is_main_frame)
        QtGui.QDesktopServices.openUrl(url)
        return False

    def createWindow(self, _type):
        # « nouvel onglet » : adresse reçue par une page jetable, puis aiguillée
        page = QtWebEngineCore.QWebEnginePage(self.profile(), self)

        def route(url):
            if self._is_local(url):
                self._view.setUrl(url)
            elif url.scheme() in ("http", "https"):
                QtGui.QDesktopServices.openUrl(url)
            page.deleteLater()

        page.urlChanged.connect(route)
        return page


class JupyterView(QtWebEngineWidgets.QWebEngineView):
    """Vue JupyterLab : à placer dans un onglet ou un panneau de la fenêtre."""

    def __init__(self, parent=None):
        super().__init__(parent)
        # profil propre à la vue, sans cache ni cookies sur disque
        self._profile = QtWebEngineCore.QWebEngineProfile(self)
        self._profile.downloadRequested.connect(self._download)
        self.setPage(_Page(self._profile, self))
        self._url = None
        self._dark = False
        self.loadFinished.connect(lambda ok: ok and self._apply_theme())

    def origin(self):
        """(hôte, port) du serveur affiché, ou None."""
        return None if self._url is None else (self._url.host(), self._url.port())

    def open(self, url: QtCore.QUrl) -> None:
        """Affiche le serveur (signal ready de JupyterServer)."""
        self._url = QtCore.QUrl(url)
        self.setUrl(self._url)

    def set_dark(self, dark: bool) -> None:
        """Thème de JupyterLab accordé à celui de l'application."""
        self._dark = bool(dark)
        self._apply_theme()

    def theme_script(self) -> str:
        theme = THEME_DARK if self._dark else THEME_LIGHT
        # l'application JupyterLab n'existe qu'après le chargement de ses extensions
        return ("(function apply(n){var app=window.jupyterapp;"
                "if(app&&app.commands.hasCommand('apputils:change-theme')){"
                f"app.commands.execute('apputils:change-theme',{{theme:{json.dumps(theme)}}});"
                "}else if(n<150){setTimeout(function(){apply(n+1);},200);}})(0);")

    def _apply_theme(self):
        if self._url is not None:
            self.page().runJavaScript(self.theme_script())

    def _download(self, download):
        """Export d'un notebook, téléchargement d'un fichier : choix du nom par l'utilisateur."""
        start = pathlib.Path(download.downloadDirectory()) / download.downloadFileName()
        name, _ = QtWidgets.QFileDialog.getSaveFileName(self, "Enregistrer", str(start))
        if not name:
            download.cancel()
            return
        target = pathlib.Path(name)
        download.setDownloadDirectory(str(target.parent))
        download.setDownloadFileName(target.name)
        download.accept()
