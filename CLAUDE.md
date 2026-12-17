# qtsocle — contexte pour Claude

Paquet Python partagé par les applications de bureau de l'utilisateur (GLviewer, RLCmeter,
CoolingTool) : thème, fenêtre d'options, démarrage, chemins, réglages, outils de test,
construction de l'exécutable. Contient aussi le template d'une nouvelle application.
Dépôt : https://github.com/florianmontaut/qtsocle (branche `main`).

## Travailler avec l'utilisateur

- Répondre en **français**. Avis francs, formulés avec douceur.
- Ne committer / pousser que sur demande explicite.
- Proposer et discuter l'approche avant un développement important.

## Environnement

- Python 3.11, PyQt6 6.4.2, pyqtgraph 0.13.3, pyqtdarktheme 2.1.0, PyInstaller 6, pytest.
- Interpréteur du poste : `..\..\env\Scripts\python.exe`.
- Tests : `python -m pytest` (rapides), `python -m pytest --exe` (construit et lance un
  exécutable d'essai par mode, un fichier et dossier, 4 minutes). À relancer avec `--exe` après toute modification de
  `build.py`, `paths.py`, `app.py` ou du template.

## Architecture

- `src/qtsocle/` : le paquet. Ressources embarquées : `icons/*.svg`, `ui/options.ui`
  (déclarées dans `pyproject.toml`, embarquées dans l'exécutable par `--collect-data`).
- `template/` : squelette d'application, avec `__APP_NAME__` à la place du nom.
  `gitignore.txt` y devient `.gitignore` dans le projet créé.
- `new_project.py` : crée un projet à partir du template.
- `build.py` : PyInstaller, un seul fichier par défaut ; `--onedir` (0.2.0, argument
  `onedir` de `build` / `command`, `executable_path`) : dossier `dist/<nom>/`, démarrage
  rapide (pas de décompression à chaque lancement). TektroWizard l'utilise.
- `tests/` : `test_template.py` crée un vrai projet et lance ses tests, son démarrage et
  (avec `--exe`) son exécutable.

## Règles du socle

- N'entre ici que du code **déjà identique dans deux applications**. Le reste s'écrit
  d'abord dans une application, et se remonte quand une deuxième en a besoin.
- Les applications dépendent de l'interface publique : ne pas renommer ni changer une
  signature sans monter la version et le signaler. Ajouter plutôt que modifier.
- Aucune dépendance vers une application, ni vers numpy / scipy / pandas.
- Ne jamais écrire à côté du code : dans l'exécutable, ce dossier est temporaire.
  Données de l'utilisateur : `paths.user_data_dir`.
- `theme.py` et `options_panel.py` viennent de RLCmeter (eux-mêmes de GLviewer). Les
  fonctions d'annotation de `theme.py` ne servent qu'à GLviewer : gardées pour sa migration.

## Non fait

- RLCmeter et GLviewer n'utilisent pas encore le socle (ils ont leur copie dans
  `ressources/`). CoolingTool l'utilise.
- Le patron de librairie de composants (JSON versionné, brouillons, tri / filtre) reste
  dans RLCmeter : à remonter quand CoolingTool aura le sien.
- Pas encore d'étiquette de version.
