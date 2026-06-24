# Creer l'executable Windows

Ce document explique comment creer l'executable partageable de Arkadia Alq Tool.

## Prerequis

- Windows 10 ou Windows 11
- Python 3.10.x 64-bit
- Git, seulement si vous clonez le depot
- Une connexion internet pour installer les dependances Python

La version recommandee est Python 3.10.11. L'outil peut fonctionner avec d'autres versions 3.10, mais les builds officiels doivent rester en Python 3.10 pour eviter les differences de packaging.

## Installation Python 3.10

Avec winget :

```powershell
winget install --id Python.Python.3.10 --source winget
```

Verifier l'installation :

```powershell
py -3.10 --version
```

La commande doit afficher une version `Python 3.10.x`.

## Preparation du projet

Depuis la racine du depot :

```powershell
py -3.10 -m venv ..\.venv
..\.venv\Scripts\python.exe -m pip install --upgrade pip
..\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Le venv est place dans le dossier parent du projet, comme attendu par `build.ps1`.

## Lancer l'application en mode source

```powershell
..\.venv\Scripts\python.exe main.py
```

## Creer l'executable

PowerShell peut bloquer les scripts non signes. Utiliser cette commande pour lancer le build sans modifier la politique globale de Windows :

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1
```

Le script :

- utilise explicitement `..\.venv\Scripts\python.exe`
- affiche la version Python utilisee
- nettoie les anciens dossiers `build` et `dist`
- inclut `style.qss`, `Icon1.ico`, `data/` et `UI/` dans le bundle
- lance PyInstaller
- genere un executable unique

Resultat attendu :

```text
dist\Arkadia-Alq-Tool.exe
```

Dans les logs PyInstaller, verifier ces lignes :

```text
Python: 3.10.x
Python environment: ...\GF alchi\.venv
```

## Distribuer l'executable

Pour partager l'outil avec d'autres personnes, publier uniquement :

```text
dist\Arkadia-Alq-Tool.exe
```

L'utilisateur final n'a pas besoin d'installer Python.

Les donnees et icones necessaires sont embarquees dans l'executable PyInstaller.

Notes importantes :

- Windows Defender ou SmartScreen peut afficher un avertissement parce que l'executable n'est pas signe avec un certificat de code signing.
- Garder le nom `Arkadia-Alq-Tool.exe` pour que les utilisateurs reconnaissent facilement l'application.
- Refaire un build propre avant chaque release officielle.

## Nettoyage avant un nouveau build

Le script `build.ps1` supprime deja `build` et `dist`. Si besoin, supprimer aussi les caches Python :

```powershell
Get-ChildItem -Recurse -Directory -Filter __pycache__ | Remove-Item -Recurse -Force
```

## Probleme courant

Si le build utilise Python 3.14 ou une autre version, verifier :

```powershell
..\.venv\Scripts\python.exe --version
```

Si ce n'est pas Python 3.10.x, recreer le venv :

```powershell
Remove-Item ..\.venv -Recurse -Force
py -3.10 -m venv ..\.venv
..\.venv\Scripts\python.exe -m pip install --upgrade pip
..\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Build via GitHub Actions

Le depot contient un workflow :

```text
.github/workflows/release.yml
```

Il build automatiquement l'executable sur Windows avec Python 3.10 :

- a chaque push sur `main`, il produit un artefact telechargeable
- a chaque tag `v*`, il cree une release GitHub et attache l'executable

Pour declencher une release :

```powershell
git tag -a v1.0.0 -m "Release v1.0.0"
git push origin main
git push origin v1.0.0
```
