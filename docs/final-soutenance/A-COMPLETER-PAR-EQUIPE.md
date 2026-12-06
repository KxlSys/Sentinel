# Éléments à compléter par les étudiants - identité et contributions réelles

Ce fichier ne contient volontairement aucun nom ni aucune contribution inventée. Les étudiants complètent eux-mêmes les faits qu'ils peuvent attester.

## Emplacements autorisés pour les noms et prénoms

| Document | Emplacement | À compléter par |
|---|---|---|
| `docs/documentation-technique.md` | section d'équipe à ajouter seulement si l'équipe le souhaite | les quatre étudiants |
| `docs/journal-equipe.md` | tableau « Équipe » et entrées personnelles | chaque étudiant pour sa ligne/son entrée |
| document de répartition des responsabilités | tableau A/B/C/D | l'équipe après accord commun |
| `docs/final-soutenance/ASSR-Sentinel-Membre-*.md` | en-tête de son dossier individuel | l'étudiant concerné |

Ne jamais placer les noms dans l'interface web, le tableau de bord, la CLI, `src/`, `web/`, les rapports générés ou le PowerPoint sans instruction complémentaire explicite.

## Répartition officielle à confirmer par l'équipe

| Membre | Responsabilités à comprendre et présenter |
|---|---|
| A | validation des données, inventaires CSV/JSON, configuration, commandes Python, menu, erreurs |
| B | simulation, UP/DOWN/ERROR, disponibilité, résultats machine/global, principe TCP non implémenté |
| C | parsing SSH, événements, statistiques, fenêtres, R1/R2, déduplication d'alertes |
| D | alertes, incidents, statuts, historique, JSON, exports CSV/JSON/TXT |

Chaque membre lit aussi les trois autres dossiers et le guide commun.

## Entrée honnête à rédiger dans le journal d'équipe

Copier le modèle existant de `docs/journal-equipe.md` pour documenter uniquement :

- les fichiers réellement relus ;
- les tests réellement exécutés et leur résultat ;
- les jeux de données ou scénarios réellement préparés ;
- les difficultés rencontrées et décisions prises ;
- l'aide IA reçue, ce qui a été vérifié personnellement et ce qui ne l'a pas été.

Ne pas attribuer rétroactivement le code, les tests ou les documents produits par une IA à un étudiant qui ne les a pas réalisés. Ne pas modifier l'historique Git pour changer une attribution historique. Garder la déclaration `docs/transparence-ia.md` exacte et à jour.

## Check-list collective avant livraison

- [ ] Les quatre noms sont complétés uniquement dans les documents autorisés.
- [ ] Chaque étudiant a ajouté sa propre entrée de journal, avec une description exacte.
- [ ] Les quatre dossiers ont été lus, et chacun a expliqué au moins une fonction hors de son périmètre.
- [ ] La démonstration CLI a été répétée sans Internet dans une copie temporaire.
- [ ] Le PowerPoint n'a pas été modifié pour ajouter des noms sans instruction de l'équipe.
- [ ] La branche documentaire a été relue, avec le diff et les liens contrôlés.
