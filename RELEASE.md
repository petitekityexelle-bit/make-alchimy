# Procedure de release

## Version

Utiliser des tags SemVer :

```text
v1.0.0
v1.0.1
v1.1.0
```

## Checklist

1. Verifier que le venv utilise Python 3.10 :

```powershell
..\.venv\Scripts\python.exe --version
```

2. Installer ou mettre a jour les dependances :

```powershell
..\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

3. Compiler les fichiers Python :

```powershell
..\.venv\Scripts\python.exe -m compileall -q .
```

4. Creer l'executable localement si vous voulez verifier avant push :

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1
```

5. Verifier que le fichier existe :

```powershell
Get-Item .\dist\Arkadia-Alq-Tool.exe
```

6. Creer un tag Git :

```powershell
git tag -a v1.0.0 -m "Release v1.0.0"
git push origin main
git push origin v1.0.0
```

7. Pousser le tag. GitHub Actions creera la release et attachera `Arkadia-Alq-Tool.exe` automatiquement :

```powershell
git push origin main
git push origin v1.0.0
```

Le workflow utilise :

```text
.github/workflows/release.yml
```

Il peut aussi etre lance manuellement depuis l'onglet Actions de GitHub avec `workflow_dispatch`.

## Notes de release conseillees

Inclure :

- changements principaux
- version Python utilisee pour le build
- nom exact de l'executable
- avertissement SmartScreen si l'executable n'est pas signe
