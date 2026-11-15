import json
import sys
import time
import urllib.error
import urllib.request

import pytest

# QtWebEngine : importé avant la création de l'application Qt (à la collecte des tests)
jupyter = pytest.importorskip("qtsocle.jupyter")
from PyQt6 import QtCore  # noqa: E402


def wait(condition, timeout_s=60.0):
    end = time.monotonic() + timeout_s
    while time.monotonic() < end:
        QtCore.QCoreApplication.processEvents()
        if condition():
            return True
        time.sleep(0.05)
    return False


# --- configuration (rapide)

def test_serveur_lie_a_la_boucle_locale(tmp_path):
    config = jupyter.server_config(8899, tmp_path)
    server = config["ServerApp"]
    assert server["ip"] == "127.0.0.1"
    assert server["port"] == 8899 and server["port_retries"] == 0
    assert server["allow_remote_access"] is False
    assert server["open_browser"] is False
    assert server["root_dir"] == str(tmp_path)


def test_rien_ne_contacte_internet(tmp_path):
    lab = jupyter.server_config(8899, tmp_path)["LabApp"]
    assert lab["news_url"] is None
    assert lab["check_for_updates_class"].endswith("NeverCheckForUpdate")
    assert lab["extension_manager"] == "readonly"
    disabled = jupyter.page_config()["disabledExtensions"]
    assert disabled["@jupyterlab/apputils-extension:announcements"] is True
    assert disabled["@jupyterlab/extensionmanager-extension"] is True


def test_configuration_ecrite_dans_le_dossier_prive(tmp_path):
    jupyter.write_config(tmp_path / "config", 8899, tmp_path / "notes")
    server = json.loads((tmp_path / "config" / "jupyter_server_config.json")
                        .read_text(encoding="utf-8"))
    assert server["ServerApp"]["port"] == 8899
    page = json.loads((tmp_path / "config" / "labconfig" / "page_config.json")
                      .read_text(encoding="utf-8"))
    assert page == jupyter.page_config()


def test_jeton_par_l_environnement_et_pas_la_ligne_de_commande(qapp, tmp_path):
    server = jupyter.JupyterServer(tmp_path)
    server.token, server.runtime_dir = "secret", tmp_path / "runtime"
    env = server.environment()
    assert env.value("JUPYTER_TOKEN") == "secret"
    assert env.value("JUPYTER_CONFIG_DIR") == str(tmp_path / "jupyter" / "config")
    assert env.value("JUPYTER_RUNTIME_DIR") == str(tmp_path / "runtime")
    assert not env.contains("JUPYTER_CONFIG_PATH")


def test_port_libre_sur_la_boucle_locale():
    assert 0 < jupyter.free_port() < 65536


def test_executable_sans_interpreteur_refuse(monkeypatch):
    monkeypatch.setattr(jupyter.paths, "is_frozen", lambda: True)
    with pytest.raises(ValueError, match="interpréteur"):
        jupyter.default_python()


def test_interpreteur_introuvable_signale(qapp, tmp_path):
    server = jupyter.JupyterServer(tmp_path, python=str(tmp_path / "absent.exe"))
    messages = []
    server.failed.connect(messages.append)
    server.start()
    assert wait(lambda: messages, 10)
    assert "JupyterLab ne démarre pas" in messages[0]
    assert not server.is_running()


def test_theme_de_la_vue(qapp):
    view = jupyter.JupyterView()
    try:
        view.set_dark(True)
        assert jupyter.THEME_DARK in view.theme_script()
        view.set_dark(False)
        assert jupyter.THEME_LIGHT in view.theme_script()
        assert view.origin() is None
        view._url = QtCore.QUrl("http://127.0.0.1:8899/lab")
        assert view.origin() == ("127.0.0.1", 8899)
    finally:
        view.deleteLater()


# --- vrai serveur (lent : --jupyter)

def _get(url, token=None):
    headers = {"Authorization": f"token {token}"} if token else {}
    return urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=5)


@pytest.mark.jupyter
def test_vrai_serveur_prive_puis_arret(qapp, tmp_path):
    pytest.importorskip("jupyterlab")
    server = jupyter.JupyterServer(tmp_path, python=sys.executable)
    urls = []
    server.ready.connect(urls.append)
    server.failed.connect(lambda msg: pytest.fail(msg + "\n" + server.log()))
    server.start()
    assert wait(lambda: urls), server.log()
    base = f"http://127.0.0.1:{server.port}"
    try:
        assert server.token not in " ".join(server._process.arguments())
        # sans jeton : refusé ; avec : accepté
        with pytest.raises(urllib.error.HTTPError) as refused:
            _get(base + "/api/status")
        assert refused.value.code == 403
        assert _get(base + "/api/status", server.token).status == 200
        # nouvelles et mises à jour coupées côté serveur
        news = json.load(_get(base + "/lab/api/news", server.token))
        assert news["news"] == []
        update = json.load(_get(base + "/lab/api/update", server.token))
        assert update["notification"] is None
        # page servie : extensions réseau désactivées, application exposée
        page = _get(base + "/lab", server.token).read().decode("utf-8")
        assert "@jupyterlab/apputils-extension:announcements" in page
        assert '"exposeAppInBrowser": true' in page
    finally:
        server.stop()
    assert not server.is_running()
    assert not server.runtime_dir.exists()
