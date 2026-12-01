# Annexe de transparence — utilisation de l'IA générative

Cahier des charges §12 : l'IA est autorisée, mais toute portion de code conservée doit être
**comprise et défendue** par les membres. Cette annexe est tenue à jour pendant tout le projet.

## 1. Outils utilisés

| Outil | Rôle | Depuis |
|---|---|---|
| ChatGPT (OpenAI) | Consultant technique et auditeur : architecture, rédaction des instructions de phase, analyse et audit des rapports, arbitrage des décisions techniques ; génération de **maquettes visuelles** de l'interface | Phase 0 |
| Claude (Anthropic), via Claude Code | Assistant de développement : propositions et implémentation du code, des tests, des données fictives et de la documentation ; exécution des tests ; publication Git autorisée | Phase 0 |

## 2. Phase 0 — FOUNDATION (30/11/2026)

### Nature des propositions générées

Claude a produit **l'intégralité** du contenu initial du dépôt à partir d'une instruction de phase détaillée :

- arborescence, `pyproject.toml`, `.gitignore`, `.editorconfig`, `.gitattributes` ;
- `src/config.py` (implémentation complète), `src/models.py`, `src/exceptions.py`, `main.py` (menu) ;
- les squelettes `inventory.py`, `supervision.py`, `logs.py`, `incidents.py`, `rapports.py`
  (signatures + `NotImplementedError`, sans code métier) ;
- 42 tests automatisés, données fictives (`data/`), workflow CI, modèles GitHub ;
- toute la documentation de `docs/`, `README.md`, `CONTRIBUTING.md`, `CHANGELOG.md`.

### Exemple de prompt (extrait)

> « Tu interviens en qualité d'agent de développement technique principal du projet ASSR Sentinel […]
> Cette phase doit exclusivement établir les fondations du projet […] Ne pas développer intégralement
> les fonctionnalités métier à cette étape. […] Aucun faux test, aucun test vide présenté comme réussi. »

### Vérifications effectivement réalisées

| Vérification | Par | Résultat |
|---|---|---|
| Lecture du cahier des charges PDF (extraction texte) | Claude | exigences F1-F6, cas limites §6, livrables §10 recensés |
| `python -m compileall -q src main.py tests` | Claude | OK |
| `python -m unittest discover -s tests -v` | Claude | 42 tests, tous réussis (Windows 11, Python 3.13.14) |
| `python -m json.tool` sur `config.json` et `data/*.json` | Claude | OK |
| Lancement réel de `main.py` (menu, choix invalide, config absente, `--help`) | Claude | comportement conforme, codes de sortie 0 / 1 |
| CI GitHub Actions | — | **non exécutée** (aucun dépôt distant à ce stade) |
| Exécution sous Python 3.11 / 3.12, Linux, macOS | — | **non vérifiée localement** (prévue via la CI) |
| Relecture humaine du code | — | **pas encore effectuée** |

### Ce que l'équipe doit encore comprendre et valider

- [ ] `config.py` : pourquoi `True` est refusé comme entier ; résolution des chemins depuis le dossier de la config.
- [ ] `models.py` : rôle de chaque dataclass, `StrEnum`, table `ALLOWED_TRANSITIONS`.
- [ ] `main.py` : codes de sortie, gestion de `EOFError` / `KeyboardInterrupt`, injection de `input_func` pour les tests.
- [ ] `tests/test_architecture.py` : analyse des imports avec `ast`.
- [ ] Stratégies prévues (`docs/contracts.md` §8) : déduplication par empreinte + rang d'occurrence, `alert_id` stable, écriture atomique.
- [ ] Décisions : fenêtre inclusive, règles de rejet de l'inventaire, service sans scénario = ERROR (arbitrées en P0-FINAL, voir `decisions.md`).
- [ ] P0-FINAL : `main.configure_output_encoding` et son test (ANO-P0-001), mode commandes et codes de sortie, `affichage.color_supported`.

## 3. P0-FINAL — Consolidation et publication (30/11/2026)

### Nature des aides

- **ChatGPT** a audité le rapport de Phase 0 (verdict : validation conditionnelle) et arbitré les décisions
  techniques (fenêtre inclusive, règles d'inventaire, version `1.0.0.dev0`, mode commandes…), reprises dans
  [`decisions.md`](decisions.md) (INT-01 à INT-19). Il a aussi généré des **maquettes conceptuelles** de la CLI
  (thème sombre, accents cyan) : ce sont des références visuelles, **pas des captures** du logiciel, et leurs
  chiffres sont illustratifs. Elles ne sont pas incluses dans le dépôt.
- **Claude** a lu le support S3, implémenté la consolidation (mode commandes, `affichage.py`, tests
  structurels et de non-régression), rédigé les nouveaux documents, reproduit l'anomalie ANO-P0-001 dans une
  copie isolée, et publié la branche sur le dépôt officiel.

### Exemple de prompt (extrait)

> « Le support S3 complète le cahier des charges sans remplacer ses exigences fonctionnelles. […]
> Ne renseigner un statut OK ou KO que sur la base d'une exécution réelle correspondant au périmètre du test. »

### Vérifications réalisées

| Vérification | Par | Résultat |
|---|---|---|
| Lecture du support S3 (extraction du texte du .docx) | Claude | activités, Crash Test, 10 questions recensés |
| Suite de tests complète | Claude | 68/68 réussis (Windows 11, Python 3.13.14) |
| Reproduction d'ANO-P0-001 avec l'ancien code (copie isolée) et échec du test de non-régression sans correctif | Claude | prouvé (voir `journal-anomalies.md`) |
| Recherche de secrets, données personnelles, chemins personnels dans tout l'historique publié | Claude | aucun trouvé |
| CI GitHub Actions | GitHub | 12/12 jobs réussis sur `fe10771` (push + PR) |
| Audit indépendant du code publié | ChatGPT | à venir |
| Relecture humaine du code | — | **toujours pas effectuée** |

### Limites des contributions actuelles

- Aucun code métier (F1 à F5) : les tests existants ne valident que le socle.
- Toutes les décisions marquées « Validée » doivent encore être **comprises et confirmées par l'équipe**.
- La validation technique (tests, CI, audit IA) **ne remplace pas** la maîtrise individuelle exigée par l'enseignant (CDC §12).

## 4. P0-GATE — Qualification finale (30/11/2026)

- **ChatGPT** : arbitrages définitifs INT-12, INT-20, INT-21 ; point de vigilance sur la déduplication R2.
- **Claude** : audit ciblé du socle par sondage d'entrées limites, correction de 4 anomalies réelles
  (ANO-P0-002 à 005) et d'un défaut de conception des tests (ANO-P0-006), révision de la clé des alertes R2,
  spécification des journaux SSH, fiches de mission, 18 nouveaux tests. Chaque test de non-régression a été
  exécuté contre une copie où la correction était retirée (échec constaté), puis contre la branche (succès).
- **Vérifications humaines :** toujours **aucune** à ce jour.

## 5. Implémentation (`feature/core`, 30/11/2026)

Sur instruction de l'utilisateur (simplification : priorité à une application fonctionnelle), **Claude** a
implémenté l'ensemble des fonctionnalités F1 à F6 (inventaire, supervision, journaux et R1 / R2, incidents,
sauvegarde, rapports, menu et commandes), 80 tests métier, la documentation technique, le Crash Test
(10 cas exécutés réellement) et les rapports exemples.

Vérifications réalisées par Claude : exécution de chaque commande sur les données de démonstration ; 166 tests
(164 réussis, 2 ignorés) ; Crash Test 10/10. Trois de ses propres tests étaient faux au premier lancement
(attentes erronées sur le tri des fuseaux, sur « une rafale = une alerte » et sur la fenêtre inclusive) :
ils ont été corrigés, pas le code, après vérification du comportement attendu. Un défaut réel trouvé à
l'essai (`incidents --show 1` refusait le numéro court) a été corrigé avant le commit.

**Vérifications humaines : aucune à ce jour.** Chaque membre doit pouvoir expliquer le code de son module
(CDC §12) : les fonctions sont volontairement courtes et commentées pour cela.

## 6. Finalisation (30/11/2026)

- **Claude** : améliorations visuelles, captures (rendu SVG de la sortie réelle du programme), analyse des
  fichiers d'un membre de l'équipe, jeu de données inédit, correction d'ANO-DEV-001, documentation et contenu
  de la soutenance.
- Les fichiers reçus du camarade contiennent un dossier « Claude outputs » : l'usage éventuel d'un outil d'IA
  pour **sa** contribution est à déclarer par lui-même ci-dessous.
- **ChatGPT** : maquettes visuelles de référence et audit des rapports.
- **Vérifications humaines : aucune consignée à ce jour.**

## 7. Livraison v1.0.0 (30/11/2026)

- **Claude** : fusion des PR #1 et #2 (merge commits, après vérification des SHA, du diff et de la CI), version 1.0.0,
  support PowerPoint de soutenance (`docs/soutenance/ASSR-Sentinel-Soutenance.pptx`, généré par script puis
  vérifié visuellement dans PowerPoint), guide de l'étudiant, captures régénérées.
- Les deux tests ignorés ont été remplacés par un test réel (mécanisme « non implémenté »), sans gonfler le total.
- **Vérifications humaines : aucune consignée à ce jour** ; les noms des membres restent à compléter par eux-mêmes.

## 8. Interface web v1.1 (30/11/2026)

- **Claude** : conception et développement de l'interface web (Flask, gabarits, CSS, graphiques SVG),
  15 tests web, documentation de déploiement, captures réelles (Chrome sans interface, émulation d'un
  smartphone de 390 px). Un défaut trouvé à l'essai (jeton CSRF invisible dans les macros Jinja) a été
  corrigé avant le premier commit.
- Pas de vérification humaine consignée ; le déploiement sur le serveur est confié à un autre outil
  (Muse IA) après validation.

## 8 bis. Interface web interactive v1.2 (01/12/2026)

- **ChatGPT** (auditeur) : cahier des charges des six améliorations et validation du diagnostic.
- **Claude** : développement (imports, jeux de données, exécutions, historique, tableau de bord, filtres,
  JavaScript natif), 25 tests web supplémentaires, démonstration en 15 étapes dans Chrome sans interface avec
  redémarrage réel du serveur, captures réelles, documentation. Défauts trouvés pendant la démonstration et
  corrigés : requête favicon en 404, sélecteur de jeu non réinitialisé après actualisation ciblée, colonnes
  de graphique démesurées avec une seule exécution, libellés « le inventaire » / « journal ssh ».
- **Muse IA** : déploiement et recette sur le serveur de l'équipe, après validation de la publication (non réalisés au moment de la publication).
- Pas de vérification humaine consignée.

## 9. Phases suivantes

Pour chaque phase, ajouter : outil, objet de l'aide, extrait de prompt, ce qui a été conservé/modifié,
vérifications **réellement** faites et par qui. Ne jamais déclarer une vérification humaine qui n'a pas eu lieu.

| Date | Membre | Outil | Objet | Conservé / modifié | Vérification |
|---|---|---|---|---|---|
| | | | | | |
