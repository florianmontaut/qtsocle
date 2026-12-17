import pathlib
import sys

from qtsocle import build


def test_un_seul_fichier_par_defaut():
    cmd = build.command("main.py", "Appli", data=["ressources"])
    assert "--onefile" in cmd and "--onedir" not in cmd
    assert cmd[-1] == "main.py"
    assert build.executable_path("racine", "Appli") == pathlib.Path(
        "racine", "dist", "Appli" + (".exe" if sys.platform == "win32" else ""))


def test_dossier_onedir():
    cmd = build.command("main.py", "Appli", onedir=True)
    assert "--onedir" in cmd and "--onefile" not in cmd
    assert build.executable_path("racine", "Appli", onedir=True) == pathlib.Path(
        "racine", "dist", "Appli", "Appli" + (".exe" if sys.platform == "win32" else ""))


def test_option_onedir_en_ligne_de_commande(monkeypatch, tmp_path):
    calls = []
    monkeypatch.setattr(build, "build",
                        lambda *a, **k: calls.append((a, k)) or tmp_path / "x.exe")
    assert build.main(["main.py", "--name", "Appli", "--onedir"]) == 0
    assert calls[0][1] == {"onedir": True}
    build.main(["main.py", "--name", "Appli"])
    assert calls[1][1] == {"onedir": False}
