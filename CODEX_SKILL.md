# Skill Codex

Un skill local Codex a ete cree pour maintenir ce projet :

```text
C:\Users\alexa\.codex\skills\make-alchimy
```

Il sert a guider Codex pour :

- maintenir le projet Arkadia Alq Tool
- verifier que le build utilise Python 3.10
- creer l'executable Windows avec PyInstaller
- utiliser la CI/CD GitHub Actions pour les releases
- preparer les commits, tags et releases GitHub
- retrouver les fichiers importants du projet

## Utilisation

Dans Codex, demander par exemple :

```text
Use $make-alchimy to rebuild the executable and prepare a release.
```

ou en francais :

```text
Utilise $make-alchimy pour mettre a jour l'outil, creer l'executable et preparer une release.
```

Le skill rappelle que les builds officiels doivent utiliser Python 3.10.x et que l'executable attendu est :

```text
dist\Arkadia-Alq-Tool.exe
```
