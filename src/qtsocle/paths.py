# qtsocle/paths.py
"""
Emplacements des fichiers, que l'application tourne depuis ses sources ou depuis un
exécutable PyInstaller.

Deux familles à ne pas confondre :
    - ressources en lecture seule (icônes, .ui) : livrées avec le code. Dans un exécutable
      en un seul fichier, elles sont décompressées dans un dossier temporaire, effacé à la
      fermeture : ne jamais y écrire ;
    - données de l'utilisateur (réglages, librairie, brouillons, journal) : dans
      %APPDATA%\\<application>, voir user_data_dir.
"""
import os
import pathlib
import sys

# remplace le dossier de données (tests, poste partagé, clé USB)
ENV_DATA_DIR = "QTSOCLE_DATA_DIR"


def is_frozen() -> bool:
    """Vrai dans un exécutable PyInstaller."""
    return bool(getattr(sys, "frozen", False)) and hasattr(sys, "_MEIPASS")


def bundle_root(main_file) -> pathlib.Path:
    """
    Racine des ressources de l'application : dossier de main.py depuis les sources,
    dossier de décompression dans un exécutable.
    """
    if is_frozen():
        return pathlib.Path(sys._MEIPASS)
    return pathlib.Path(main_file).resolve().parent


def user_data_dir(app_name: str, dev_root=None) -> pathlib.Path:
    """
    Dossier des données de l'utilisateur, créé au besoin :
        - variable d'environnement QTSOCLE_DATA_DIR si elle est définie ;
        - dev_root, s'il est donné et que l'application tourne depuis ses sources (les
          essais de développement ne touchent pas aux données réelles du poste) ;
        - sinon %APPDATA%\\<app_name> (~/.config/<app_name> hors Windows).
    """
    forced = os.environ.get(ENV_DATA_DIR)
    if forced:
        folder = pathlib.Path(forced)
    elif dev_root is not None and not is_frozen():
        folder = pathlib.Path(dev_root)
    else:
        appdata = os.environ.get("APPDATA")
        base = pathlib.Path(appdata) if appdata else pathlib.Path.home() / ".config"
        folder = base / app_name
    folder.mkdir(parents=True, exist_ok=True)
    return folder
