# qtsocle/build.py
"""
Construction de l'exécutable d'une application (PyInstaller, un seul fichier .exe).

    python -m qtsocle.build main.py --name MonAppli --icon ressources/icons/icon.ico
                                    --data ressources

Résultat : dist/MonAppli.exe, à côté de main.py. Les ressources de qtsocle (icônes, .ui)
sont embarquées d'office ; chaque --data embarque un dossier de l'application, au même
chemin relatif que dans les sources.
"""
import argparse
import os
import pathlib
import subprocess
import sys

PACKAGE_PARENT = pathlib.Path(__file__).resolve().parent.parent


def command(script, name: str, icon=None, data=(), console: bool = False,
            extra=()) -> list:
    """Ligne de commande PyInstaller (script et dossiers relatifs au dossier du script)."""
    cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
           "--onefile", "--console" if console else "--windowed",
           "--name", name,
           "--paths", str(PACKAGE_PARENT),
           "--collect-data", "qtsocle"]
    if icon is not None:
        cmd += ["--icon", str(icon)]
    for folder in data:
        folder = pathlib.PurePath(folder)
        cmd += ["--add-data", f"{folder}{os.pathsep}{folder.as_posix()}"]
    return cmd + list(extra) + [str(script)]


def build(script, name: str, icon=None, data=(), console: bool = False,
          extra=()) -> pathlib.Path:
    """Construit l'exécutable et renvoie son chemin."""
    script = pathlib.Path(script).resolve()
    root = script.parent
    env = dict(os.environ)
    # qtsocle lancé depuis ses sources (non installé) : visible de PyInstaller
    env["PYTHONPATH"] = os.pathsep.join(
        [str(PACKAGE_PARENT)] + ([env["PYTHONPATH"]] if env.get("PYTHONPATH") else []))
    subprocess.run(command(script.name, name, icon, data, console, extra),
                   cwd=root, env=env, check=True)
    suffix = ".exe" if sys.platform == "win32" else ""
    return root / "dist" / f"{name}{suffix}"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python -m qtsocle.build", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("script", help="point d'entrée de l'application (main.py)")
    parser.add_argument("--name", required=True, help="nom de l'exécutable")
    parser.add_argument("--icon", help="icône .ico de l'exécutable")
    parser.add_argument("--data", action="append", default=[],
                        help="dossier de ressources à embarquer (répétable)")
    parser.add_argument("--console", action="store_true",
                        help="garde une console (mise au point)")
    args, extra = parser.parse_known_args(argv)
    path = build(args.script, args.name, args.icon, args.data, args.console, extra)
    print(f"Exécutable : {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
