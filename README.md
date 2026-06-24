# Arkadia Alq Tool

Application Windows pour creer, modifier et exporter des configurations d'alchimie Grand Fantasia / Arkadia.

L'outil fournit une interface graphique pour preparer les slots d'alchimie, retrouver les items depuis les fichiers de donnees du jeu, afficher les icones et exporter les resultats en SQL ou CSV.

## Fonctionnalites

- Interface PySide6.
- Recherche d'items par nom ou ID.
- Preview des icones depuis `UI/itemicon`.
- Gestion des slots par jour.
- Export SQL ou CSV.
- Support des types d'alchimie `Alq-N`, `Alq-M` et `Alq-S`.
- Build Windows en executable unique avec PyInstaller.
- CI/CD GitHub Actions pour generer l'executable et publier les releases taguees.

## Documentation

- [Utilisation de l'application](USAGE.md)
- [Creer l'executable Windows](BUILD_EXE.md)
- [Procedure de release](RELEASE.md)

## Prerequis developpeur

- Windows 10 ou Windows 11
- Python 3.10.x 64-bit
- PowerShell
- Git

## Installation locale

Depuis la racine du depot :

```powershell
py -3.10 -m venv ..\.venv
..\.venv\Scripts\python.exe -m pip install --upgrade pip
..\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Lancer depuis les sources

```powershell
..\.venv\Scripts\python.exe main.py
```

## Creer l'executable

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1
```

Le fichier final est cree ici :

```text
dist\Arkadia-Alq-Tool.exe
```

Le build officiel doit afficher `Python: 3.10.x` dans les logs PyInstaller.

## Release automatique

Le workflow GitHub Actions `.github/workflows/release.yml` build l'executable sur Windows avec Python 3.10.

Pour publier une release :

```powershell
git tag -a v1.0.0 -m "Release v1.0.0"
git push origin main
git push origin v1.0.0
```

Quand le tag `v1.0.0` est pousse, GitHub Actions cree la release et attache `Arkadia-Alq-Tool.exe`.

## Distribution

Pour les utilisateurs finaux, partager l'executable publie dans les releases GitHub. Python n'est pas requis sur leur machine.

Windows peut afficher un avertissement SmartScreen tant que l'executable n'est pas signe avec un certificat.
