import sys

import pytest

from qtsocle import paths, settings


@pytest.fixture
def appdata(tmp_path, monkeypatch):
    monkeypatch.delenv(paths.ENV_DATA_DIR, raising=False)
    monkeypatch.setenv("APPDATA", str(tmp_path / "AppData"))
    return tmp_path / "AppData"


@pytest.fixture
def frozen(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path / "_MEI123"), raising=False)
    return tmp_path / "_MEI123"


def test_donnees_dans_appdata_par_defaut(appdata):
    folder = paths.user_data_dir("MonAppli")
    assert folder == appdata / "MonAppli"
    assert folder.is_dir()


def test_donnees_de_developpement_depuis_les_sources(appdata, tmp_path):
    assert paths.user_data_dir("MonAppli", dev_root=tmp_path / "local") == tmp_path / "local"


def test_executable_dans_appdata_meme_avec_un_dossier_de_developpement(appdata, frozen,
                                                                       tmp_path):
    assert paths.is_frozen()
    assert paths.user_data_dir("MonAppli", dev_root=tmp_path / "local") \
        == appdata / "MonAppli"


def test_dossier_impose_par_l_environnement(appdata, frozen, tmp_path, monkeypatch):
    monkeypatch.setenv(paths.ENV_DATA_DIR, str(tmp_path / "impose"))
    assert paths.user_data_dir("MonAppli") == tmp_path / "impose"


def test_racine_des_ressources(tmp_path, monkeypatch):
    main_file = tmp_path / "projet" / "main.py"
    assert paths.bundle_root(main_file) == (tmp_path / "projet").resolve()
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path / "_MEI123"), raising=False)
    assert paths.bundle_root(main_file) == tmp_path / "_MEI123"


def test_reglages_aller_retour(tmp_path):
    path = tmp_path / "sous" / "dossier" / "settings.json"
    settings.save(path, {"dark_mode": True, "library_dir": "Z:/commun", "accent": "é"})
    assert settings.load(path, {"dark_mode": False, "points": 200}) \
        == {"dark_mode": True, "points": 200, "library_dir": "Z:/commun", "accent": "é"}
    assert not path.with_name("settings.json.tmp").exists()


@pytest.mark.parametrize("content", [None, "{ pas du json", "[1, 2]"])
def test_reglages_absents_ou_illisibles(tmp_path, content):
    path = tmp_path / "settings.json"
    if content is not None:
        path.write_text(content, encoding="utf-8")
    assert settings.load(path, {"points": 200}) == {"points": 200}
    assert settings.load(path) == {}
