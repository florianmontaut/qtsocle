# __APP_NAME__

Description en une ligne.

## Lancer

```
pip install -e ..\qtsocle
pip install -r requirements.txt
python main.py
python -m pytest tests
```

## Construire l'exécutable

```
build_exe.bat
```

Le résultat est `dist\__APP_NAME__.exe`, un seul fichier à diffuser.

## Où sont les données

| Lancement | Réglages, librairie, journal des erreurs |
|---|---|
| Depuis les sources | `donnees_locales\` (ignoré par git) |
| Depuis l'exécutable | `%APPDATA%\__APP_NAME__\` |

Le répertoire de la librairie se règle dans Options.
