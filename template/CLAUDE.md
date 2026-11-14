# __APP_NAME__ — contexte pour Claude

Application de bureau Python : description à compléter.

## Travailler avec l'utilisateur

- Répondre en **français**. Avis francs, formulés avec douceur.
- Ne committer / pousser que sur demande explicite.
- Proposer et discuter l'approche avant un développement important.

## Environnement

- Python 3.11, PyQt6, pyqtgraph, pytest (`requirements.txt`).
- Socle commun **qtsocle** (dépôt voisin, installé par `pip install -e ..\qtsocle`) :
  thème, icônes, fenêtre d'options, démarrage, chemins, construction de l'exécutable.
  Ne pas recopier son code ici : une correction du socle se fait dans qtsocle.
- Lancer : `python main.py`. Tests : `python -m pytest tests`. Exécutable : `build_exe.bat`.

## Architecture

- `main.py` : point d'entrée, délègue à `qtsocle.app.run`.
- `model/` : calcul et données, sans Qt.
- `view/` : fenêtres, sans logique.
- `controller/` : relie les deux.
- `ressources/` : schéma des options (`app_settings.py`), icônes propres à l'application.
- `tests/` : interface comprise, sans écran (`helpers.make_controller`, `helpers.dispose`).

## Choix de conception à respecter

- Données de l'utilisateur dans le dossier donné par `qtsocle.paths.user_data_dir`,
  jamais à côté du code : dans l'exécutable, ce dossier-là est temporaire.
- Fermeture : destruction ordonnée par `qtsocle.app.run`, modèles Qt parentés à leurs
  vues, slots en méthodes liées. Sinon plantage aléatoire en sortie.
- Tests d'interface : `dispose(ctrl)` en fin de test.
