# Utiliser Arkadia Alq Tool

Arkadia Alq Tool est une application Windows pour preparer des configurations d'alchimie Grand Fantasia / Arkadia et exporter les resultats en SQL ou CSV.

## Demarrer l'application

Double-cliquer sur :

```text
Arkadia-Alq-Tool.exe
```

Si Windows affiche un avertissement SmartScreen, cela vient du fait que l'executable n'est pas signe. Choisir `Informations complementaires`, puis `Executer quand meme` uniquement si le fichier vient d'une release officielle du depot.

## Interface principale

L'outil affiche une grille de slots d'alchimie et des controles pour configurer les objets.

Workflow typique :

1. Choisir le jour ou la section d'alchimie a preparer.
2. Cliquer sur un slot vide ou existant.
3. Rechercher un item par ID ou par nom.
4. Definir la quantite, le taux de chance, le replay, le bulletin et les options disponibles.
5. Sauvegarder le slot.
6. Repeter pour chaque slot.
7. Exporter la configuration en SQL ou CSV.

## Donnees utilisees

Le projet contient :

- `data/db/C_Item.ini`
- `data/db/C_ItemMall.ini`
- `data/Translate/T_Item..ini`
- `data/Translate/T_ItemMall.ini`
- `UI/itemicon/`

Ces fichiers servent a retrouver les objets, leurs noms et leurs icones.

## Export SQL / CSV

Avant d'exporter, verifier le type d'alchimie selectionne :

- `Alq-N`
- `Alq-M`
- `Alq-S`

L'outil utilise ce type pour choisir les valeurs de sortie adaptees aux tables cible.

Apres export, relire le fichier produit avant import en base de donnees, surtout si la configuration est destinee a un serveur public.

## Bonnes pratiques

- Garder une copie des exports importants.
- Verifier les IDs d'items avant publication.
- Ne pas modifier les fichiers `data/` sans rebuild/test complet.
- Generer l'executable depuis Python 3.10 pour les releases officielles.

## Support

Pour signaler un probleme, ouvrir une issue sur le depot GitHub avec :

- la version de la release utilisee
- une description courte du probleme
- les etapes pour reproduire
- si possible, une capture d'ecran
