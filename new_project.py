# new_project.py
"""
Crée une application à partir du dossier template/.

    python new_project.py MonAppli ..\\MonAppli

Le dossier de destination doit être absent ou vide (un dépôt git vide est accepté).
"""
import argparse
import pathlib
import re
import shutil
import sys

TEMPLATE = pathlib.Path(__file__).resolve().parent / "template"
PLACEHOLDER = "__APP_NAME__"
# fichiers dont le contenu est recopié tel quel
BINARY = {".ico", ".png", ".svg"}
# nom dans template/ -> nom dans le projet (un .gitignore dans template/ s'appliquerait
# au template lui-même)
RENAMED = {"gitignore.txt": ".gitignore"}
PACKAGES = ("model", "view", "controller", "ressources")


def create(name: str, destination) -> pathlib.Path:
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", name):
        raise ValueError(f"nom d'application invalide : {name!r} "
                         "(lettres, chiffres et _ ; commence par une lettre)")
    destination = pathlib.Path(destination)
    if destination.exists() and any(p.name != ".git" for p in destination.iterdir()):
        raise FileExistsError(f"{destination} n'est pas vide")

    for source in sorted(TEMPLATE.rglob("*")):
        relative = source.relative_to(TEMPLATE)
        if "__pycache__" in relative.parts or source.is_dir():
            continue
        target = destination / relative.with_name(RENAMED.get(source.name, source.name))
        target.parent.mkdir(parents=True, exist_ok=True)
        if source.suffix in BINARY:
            shutil.copyfile(source, target)
        else:
            text = source.read_text(encoding="utf-8").replace(PLACEHOLDER, name)
            target.write_text(text, encoding="utf-8", newline="")
    for package in PACKAGES:
        folder = destination / package
        folder.mkdir(exist_ok=True)
        (folder / "__init__.py").touch()
    return destination


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("name", help="nom de l'application (et de son exécutable)")
    parser.add_argument("destination", help="dossier du nouveau projet")
    args = parser.parse_args(argv)
    try:
        folder = create(args.name, args.destination)
    except (ValueError, FileExistsError) as error:
        print(f"Erreur : {error}", file=sys.stderr)
        return 1
    print(f"Projet {args.name} créé dans {folder.resolve()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
