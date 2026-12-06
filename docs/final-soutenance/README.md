# ASSR Sentinel - contenu pédagogique final (v1.2.1)

Ce dossier est la **source Markdown à remettre à Muse IA** pour la mise en page des documents de révision et de la présentation. Il complète les documents historiques de `docs/preparation-soutenance/`, sans les réécrire.

## Statut et périmètre

- Version étudiée : `v1.2.1` (tag Git `e5d741c9`).
- État vérifié : 223 tests automatisés réussis ; 10 pages web contrôlées dans les éléments existants du projet.
- Le développement est figé : ce dossier ne demande aucune modification de `src/`, `web/`, `main.py` ou des données de l'application.
- La CLI est la démonstration obligatoire. L'interface Flask est une valeur ajoutée facultative.
- La supervision est **simulée**. Un contrôle TCP réel est une extension facultative qui n'est pas implémentée.

## Fichiers à mettre en forme

| Priorité | Source Markdown | Livrable Muse IA attendu |
|---|---|---|
| 1 | `ASSR-Sentinel-Membre-A.md` | dossier individuel A |
| 1 | `ASSR-Sentinel-Membre-B.md` | dossier individuel B |
| 1 | `ASSR-Sentinel-Membre-C.md` | dossier individuel C |
| 1 | `ASSR-Sentinel-Membre-D.md` | dossier individuel D |
| 1 | `ASSR-Sentinel-Guide-Commun.md` | guide commun des quatre étudiants |
| 1 | `ASSR-Sentinel-Questions-Soutenance.md` | banque de questions |
| 1 | `ASSR-Sentinel-Exercices.md` | exercices, sans réponses |
| 1 | `ASSR-Sentinel-Corrections-Exercices.md` | corrections séparées |
| 1 | `ASSR-Sentinel-Scenario-Soutenance.md` | conducteur de 20 minutes et fiches de démonstration |
| 1 | `ASSR-Sentinel-Diapositives-Notes.md` | contenu et notes des 6 diapositives |
| 1 | `ASSR-Sentinel-Lancement-Hors-Ligne.md` | installation et exécution sans Internet |
| 1 | `ASSR-Sentinel-Repartition-Responsabilites.md` | répartition officielle et zone d'identité autorisée |
| 2 | `A-COMPLETER-PAR-EQUIPE.md` | emplacements autorisés pour noms et contributions réelles |

## Règles de mise en page demandées à Muse IA

- Français clair, niveau Bac+3 ; ne pas réduire les extraits de code en images.
- Présentation académique, titres hiérarchisés, pagination, tables lisibles et accents cyan inspirés de Sentinel.
- Les quatre dossiers doivent rester indépendants et facilement distribuables.
- Les corrections d'exercices doivent être un document séparé de l'énoncé.
- Préserver le texte des commandes et le code en police monospace ; conserver les chemins de fichiers et les noms de fonctions exactement.
- Ne pas ajouter les noms des étudiants au PowerPoint sans instruction explicite de l'équipe.

## Identité, responsabilités et IA

Les noms et prénoms ne sont pas connus à ce stade : ils ne doivent pas être inventés. Ils peuvent uniquement être ajoutés dans la documentation autorisée listée dans `A-COMPLETER-PAR-EQUIPE.md` (documentation technique, journal d'équipe, répartition des responsabilités et dossiers individuels). Ils ne doivent jamais être ajoutés à l'interface, à la CLI, au code métier ni aux rapports générés.

La déclaration existante `../transparence-ia.md` est l'annexe de transparence de référence. Claude et ChatGPT sont des outils d'assistance IA ; ils ne sont pas des membres humains de l'équipe. Toute attribution définitive doit être véridique et complétée par les étudiants eux-mêmes.

## Contrôles de cohérence effectués pour ce paquet

Les fonctions, extraits et commandes cités ici sont rattachés à la version `v1.2.1` du dépôt. Avant la livraison finale, exécuter les commandes de vérification de `ASSR-Sentinel-Lancement-Hors-Ligne.md`, puis conserver le résultat réel dans le journal d'équipe si l'équipe le souhaite.
