# Répartition officielle des responsabilités - ASSR Sentinel v1.2.1

Ce document est l'emplacement dédié à la répartition finale. Les noms et prénoms sont volontairement absents tant que l'équipe ne les a pas communiqués. Ils peuvent être ajoutés ici par les étudiants eux-mêmes, avec les responsabilités réellement assumées.

| Membre | Nom et prénom (à compléter par l'étudiant) | Périmètre officiel | Fichiers principaux | Démonstration |
|---|---|---|---|---|
| A |  | inventaire, validation, configuration, commandes, menu, erreurs | `src/inventory.py`, `src/config.py`, `main.py`, `src/commandes.py` | inventaire inédit et CLI |
| B |  | scénarios, UP/DOWN/ERROR, disponibilité, résultats ; principe TCP | `src/supervision.py`, `src/models.py`, `src/commandes.py` | supervision simulée |
| C |  | journaux SSH, événements, statistiques, fenêtres, R1/R2, déduplication | `src/logs.py`, `src/incidents.py`, `src/models.py` | analyse et déduplication |
| D |  | alertes, incidents, statuts, historique, JSON, exports | `src/incidents.py`, `src/rapports.py`, `src/models.py` | incident, rapport, persistance |

## Engagement commun

Chaque membre s'engage à comprendre les quatre parties : l'objectif, les entrées, les fonctions principales, les sorties et au moins un test de chacun des autres périmètres. La responsabilité attribuée ci-dessus organise la démonstration ; elle ne dispense personne de répondre à une question transversale.

## Rappels importants

- Membre B précise toujours que le contrôle TCP réel est facultatif et non implémenté.
- Les quatre étudiants ne se présentent pas comme auteurs humains d'un travail qu'ils n'ont pas réalisé. Les contributions et l'assistance IA sont documentées avec exactitude dans `docs/journal-equipe.md` et `docs/transparence-ia.md`.
- Aucun nom ne doit être recopié dans la CLI, l'interface web, le tableau de bord, les fichiers métier ou les rapports générés.
- Ne pas ajouter de noms au PowerPoint sans instruction complémentaire explicite de l'équipe.
