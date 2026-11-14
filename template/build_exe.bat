@echo off
rem Construit dist\__APP_NAME__.exe (un seul fichier). A lancer dans l'environnement Python
rem du projet, depuis ce dossier.
python -m qtsocle.build main.py --name __APP_NAME__ --icon ressources\icons\icon.ico --data ressources
