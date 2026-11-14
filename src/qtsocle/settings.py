# qtsocle/settings.py
"""Réglages d'une application, enregistrés en JSON dans le dossier de données."""
import json
import os
import pathlib


def load(path, defaults: dict | None = None) -> dict:
    """
    Réglages lus dans path, complétés par defaults. Fichier absent, illisible ou qui ne
    contient pas un dictionnaire : defaults seuls (l'application démarre toujours).
    """
    values = dict(defaults or {})
    try:
        saved = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return values
    if isinstance(saved, dict):
        values.update(saved)
    return values


def save(path, values: dict) -> None:
    """
    Enregistre values dans path (dossier créé au besoin). Écriture dans un fichier
    voisin puis remplacement : une coupure en cours d'écriture ne corrompt pas les
    réglages existants.
    """
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(values, indent=1, ensure_ascii=False, default=str),
                         encoding="utf-8")
    os.replace(temporary, path)
