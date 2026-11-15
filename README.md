# qtsocle

Socle commun des applications de bureau PyQt6 / pyqtgraph (GLviewer, RLCmeter,
CoolingTool...) : ce qui est identique d'une application à l'autre vit ici, une seule fois.

| Module | Rôle |
|---|---|
| `qtsocle.theme` | Thème clair / sombre, icônes SVG teintées, barre de titre Windows |
| `qtsocle.options_panel` | Fenêtre d'options générée à partir d'un schéma |
| `qtsocle.app` | Démarrage, fermeture ordonnée, journal des erreurs |
| `qtsocle.paths` | Ressources embarquées et données de l'utilisateur (sources ou .exe) |
| `qtsocle.settings` | Réglages enregistrés en JSON |
| `qtsocle.testing` | Outils des tests d'interface, sans écran |
| `qtsocle.build` | Construction de l'exécutable en un seul fichier (PyInstaller) |
| `qtsocle.jupyter` | JupyterLab local et privé dans la fenêtre (optionnel, voir plus bas) |

## Installer

Dans l'environnement Python des applications, depuis ce dossier :

```
pip install -e .
```

L'installation « éditable » pointe sur ce dossier : une modification du socle est vue
aussitôt par toutes les applications du poste.

## Créer une application

```
python new_project.py MonAppli ..\MonAppli
```

Le projet créé (dossier `template/`) démarre, a ses tests et son script d'exécutable :

```
cd ..\MonAppli
python main.py
python -m pytest tests
build_exe.bat
```

## Où vont les données

| Lancement | Réglages, librairie, journal des erreurs |
|---|---|
| Depuis les sources | `donnees_locales\` du projet (ignoré par git) |
| Depuis l'exécutable | `%APPDATA%\<application>\` |

La variable d'environnement `QTSOCLE_DATA_DIR` impose un autre dossier. Les chemins
réglables par l'utilisateur (librairie partagée) sont des options de l'application, dont
la valeur par défaut est dans ce dossier.

## Icônes

`theme.icon("save")` cherche `save.svg` dans les dossiers de l'application
(`theme.add_icon_dir(...)`), puis dans ceux du socle : export, file, filter, import, link,
moon, open, play, redo, save, settings, stop, table, trash, undo. Les SVG sont tracés en
`currentColor` et teintés à la couleur du thème.

## JupyterLab dans la fenêtre

`qtsocle.jupyter` lance un serveur JupyterLab en tâche de fond et l'affiche dans une vue
web (`JupyterView`). Installation : `pip install -e .[jupyter]` (PyQt6-WebEngine) et
`pip install jupyterlab` dans l'environnement qui le lance. Le module s'importe dans
`main.py` **avant** `app.run` (QtWebEngine doit être chargé avant l'application Qt).

Tout reste sur le poste : serveur lié à `127.0.0.1`, jeton aléatoire passé par
`JUPYTER_TOKEN`, nouvelles / mises à jour / gestionnaire d'extensions coupés,
configuration Jupyter privée dans `<données>\jupyter\`, vue web sans cache disque. Les
liens vers d'autres sites s'ouvrent dans le navigateur du poste.

JupyterLab n'est pas embarqué dans l'exécutable : celui-ci lance l'interpréteur d'un
environnement où il est installé (option `python` de `JupyterServer`).

## Tests

```
python -m pytest            # rapides
python -m pytest --exe      # construit aussi un exécutable d'essai et le lance (2 min)
python -m pytest --jupyter  # lance aussi un vrai serveur JupyterLab (30 s)
```

## Versions

Le numéro est dans `src/qtsocle/__init__.py`. Une étiquette git par version (`v0.1.0`) ;
une application qui doit rester figée installe l'étiquette plutôt que la copie locale.
Changement incompatible : nouvelle version mineure tant que le socle est en 0.x.
