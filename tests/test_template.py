"""Le template est vérifié en créant un vrai projet, puis en lançant ses tests."""
import os
import pathlib
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import new_project      # noqa: E402
from qtsocle import app, build, paths      # noqa: E402


def environment(**extra):
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"), QT_QPA_PLATFORM="offscreen")
    env.update(extra)
    return env


def test_projet_cree(tmp_path):
    folder = new_project.create("EssaiAppli", tmp_path / "EssaiAppli")
    for name in ("main.py", "version.py", ".gitignore", "CLAUDE.md", "build_exe.bat",
                 "model/__init__.py", "view/main_window.py",
                 "controller/main_controller.py", "ressources/icons/icon.ico",
                 "tests/test_gui.py"):
        assert (folder / name).is_file(), name
    assert not (folder / "gitignore.txt").exists()
    assert 'APP_NAME = "EssaiAppli"' in (folder / "main.py").read_text(encoding="utf-8")
    remaining = [p for p in folder.rglob("*") if p.is_file() and p.suffix != ".ico"
                 and new_project.PLACEHOLDER in p.read_text(encoding="utf-8")]
    assert remaining == []


def test_destination_non_vide_refusee(tmp_path):
    (tmp_path / "notes.txt").write_text("à garder", encoding="utf-8")
    with pytest.raises(FileExistsError):
        new_project.create("EssaiAppli", tmp_path)
    assert new_project.main(["EssaiAppli", str(tmp_path)]) == 1
    assert [p.name for p in tmp_path.iterdir()] == ["notes.txt"]


def test_depot_git_vide_accepte(tmp_path):
    (tmp_path / ".git").mkdir()
    new_project.create("EssaiAppli", tmp_path)
    assert (tmp_path / "main.py").is_file()


def test_nom_invalide(tmp_path):
    with pytest.raises(ValueError):
        new_project.create("mon appli", tmp_path / "x")


def test_les_tests_du_projet_cree_passent(tmp_path):
    folder = new_project.create("EssaiAppli", tmp_path / "EssaiAppli")
    result = subprocess.run([sys.executable, "-m", "pytest", "-q", "tests",
                             "-p", "no:cacheprovider"],
                            cwd=folder, env=environment(), capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr


def test_le_projet_cree_demarre_et_se_ferme(tmp_path):
    folder = new_project.create("EssaiAppli", tmp_path / "EssaiAppli")
    data = tmp_path / "donnees"
    env = environment(**{app.ENV_SMOKE_TEST: "1", paths.ENV_DATA_DIR: str(data)})
    result = subprocess.run([sys.executable, "main.py"], cwd=folder, env=env,
                            capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, result.stdout + result.stderr
    assert (data / "settings.json").is_file()       # réglages enregistrés à la fermeture
    assert not (data / "erreurs.log").exists()


@pytest.mark.exe
@pytest.mark.parametrize("onedir", [False, True], ids=["un_fichier", "dossier"])
def test_executable_du_projet_cree(tmp_path, onedir):
    folder = new_project.create("EssaiAppli", tmp_path / "EssaiAppli")
    exe = build.build(folder / "main.py", "EssaiAppli",
                      icon="ressources/icons/icon.ico", data=["ressources"],
                      onedir=onedir)
    assert exe.is_file()
    data = tmp_path / "donnees"
    env = dict(os.environ, **{app.ENV_SMOKE_TEST: "1", paths.ENV_DATA_DIR: str(data)})
    env.pop("PYTHONPATH", None)
    env.pop("QT_QPA_PLATFORM", None)
    # lancé hors du dossier du projet : l'exécutable ne dépend que de lui-même
    result = subprocess.run([str(exe)], cwd=tmp_path, env=env, timeout=180)
    assert result.returncode == 0
    assert (data / "settings.json").is_file()
    assert not (data / "erreurs.log").exists(), (data / "erreurs.log").read_text("utf-8")
