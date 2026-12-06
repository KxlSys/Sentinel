# Contenu des six diapositives et notes de présentation

Ce fichier est la source de contenu pour Muse IA. Il ne demande aucune modification du PowerPoint existant. Ne pas ajouter les noms des étudiants aux diapositives sans instruction ultérieure de l'équipe. Employer seulement « Membre A », « Membre B », « Membre C », « Membre D » dans cette version.

## Consignes communes de composition

- Format académique et professionnel ; titre court, sous-titre explicite, accent cyan Sentinel.
- Une idée principale par diapositive ; conserver les chiffres et chemins exacts ci-dessous.
- Les captures sont des captures réelles versionnées dans `docs/captures/`; les intégrer avec légende, jamais comme preuve inventée.
- Ne pas projeter de données de serveur, secrets, clés ou noms d'étudiants.

## Diapositive 1 - ASSR Sentinel v1.2.1

**Titre :** ASSR Sentinel v1.2.1

**Sous-titre :** Supervision simulée, analyse SSH et gestion d'incidents - soutenance

**Texte à afficher :**

- Application Python locale pour un parc fictif de serveurs.
- Inventaire JSON/CSV, supervision simulée, détection SSH R1/R2, incidents et rapports.
- CLI obligatoire, interface web Flask facultative.
- Python 3.11+ ; démonstration utilisable hors ligne.

**Chiffre vérifié à afficher :** 223 tests automatisés réussis lors de la qualification de v1.2.1.

**Capture réelle :** `docs/captures/01-accueil.svg` - légende : « Menu CLI ASSR Sentinel ».

**Notes de présentation - Membre A, 0:00-1:00 :**

« Sentinel traite des données fictives locales. Notre objectif est de montrer un parcours complet : des fichiers d'entrée jusqu'aux rapports, en passant par des alertes et incidents. La démonstration principale est la ligne de commande ; la web est une extension. »

## Diapositive 2 - Architecture et répartition

**Titre :** Un moteur Python modulaire, une CLI commune

**Sous-titre :** Séparation des responsabilités et circulation des données

**Schéma à afficher :**

```text
main.py -> src/commandes.py -> inventory | supervision | logs | incidents | rapports
                         \-> models | config | affichage | exceptions
                         \-> web/ (extension Flask facultative)
```

**Tableau à afficher :**

| Membre | Périmètre | Fonctions à citer |
|---|---|---|
| A | inventaire, configuration, CLI | `load_inventory`, `load_config`, `run_feature` |
| B | supervision simulée | `load_scenarios`, `run_simulation` |
| C | journaux et règles | `parse_files`, `detect_r1`, `detect_r2` |
| D | incidents et rapports | `change_status`, `write_json_atomic`, `export_*` |

**Notes - tous, 1:00-4:00 :**

- A (45 s) : `config.json`, inventaire, menu et commandes utilisent les mêmes traitements.
- B (45 s) : la simulation transforme scénario + inventaire en bilan.
- C (45 s) : les lignes SSH deviennent des événements puis des alertes.
- D (45 s) : les alertes deviennent des incidents persistants et exportables.

Phrase de transition : « Nous allons maintenant suivre ce parcours sur les données inédites, sans réseau. »

## Diapositive 3 - Inventaire et supervision simulée

**Titre :** Des données validées à la disponibilité des services

**Sous-titre :** Inventaire CSV/JSON, anomalies visibles, scénario local

**Texte à afficher :**

- La validation conserve les données exploitables et explique les rejets.
- Jeu inédit : 4 machines valides, 6 anomalies.
- Supervision : 7 services = 3 UP, 2 DOWN, 2 ERROR, disponibilité 43 %.
- Règles : plus récent ; à date égale, ERROR > DOWN > UP ; absence de scénario = ERROR.
- Aucun accès réseau : le contrôle TCP réel est facultatif et non implémenté.

**Captures réelles :**

- `docs/captures/02-inventaire.svg` - « Validation de l'inventaire ».
- `docs/captures/03-supervision.svg` - « Résultats simulés et bilan ».

**Notes - A puis B, 4:00-8:00 :**

- A : lancer `python main.py --config donnees_inedites/config.json --no-color inventory --environment production`; montrer une anomalie et `inventory._validate`.
- B : lancer `python main.py --config donnees_inedites/config.json --no-color supervision`; montrer `M03:22`, `M04:53`, 43 % et `_choose`.

## Diapositive 4 - Journaux SSH : R1 et R2

**Titre :** Détecter sans masquer les anomalies

**Sous-titre :** Parsing, fenêtres temporelles inclusives et déduplication

**Texte à afficher :**

- Jeu inédit : 25 lignes, 21 événements SSH, 4 lignes non reconnues signalées.
- R1 : 5 échecs d'une IP en 10 minutes, bornes inclusives.
- R2 : réussite après des échecs, même utilisateur et même IP.
- Première analyse : 2 alertes ; seconde analyse : 0 nouvelle alerte.

**Capture réelle :** `docs/captures/04-analyse-ssh.svg` - « Analyse des événements SSH et alertes ».

**Notes - C, 8:00-10:00 :**

Lancer deux fois `python main.py --config donnees_inedites/config.json --no-color analyze`. Montrer `detect_r1` et la condition `<= window`; citer l'alerte R1 `203.0.113.10` et R2 `admin` / `192.0.2.50`. Dire qu'une ligne invalide est une anomalie, pas un arrêt brutal.

## Diapositive 5 - Incidents, rapports et qualité

**Titre :** Suivre une alerte jusqu'au rapport

**Sous-titre :** Historique, persistance JSON atomique et preuves par tests

**Texte à afficher :**

- Une alerte donne au plus un incident : OPEN -> IN_PROGRESS -> RESOLVED.
- Toute transition interdite est refusée avant modification.
- Écriture sûre : temporaire, synchronisation, `os.replace`.
- Rapports : `supervision.csv`, `alertes-incidents.json`, `resume.txt`.
- 223 tests automatisés réussis ; 10 pages web vérifiées pour l'extension facultative.

**Captures réelles :**

- `docs/captures/06-incident-detail.svg` - « Incident et historique ».
- `docs/captures/07-rapports.svg` - « Rapports générés ».

**Notes - D, 10:00-12:00 :**

Lancer `incidents --convert 1`, puis le passage à `IN_PROGRESS`, puis la transition interdite vers `OPEN`. Ouvrir rapidement `out/inedit/alertes-incidents.json` après `report`. Montrer `write_json_atomic` et dire que l'ancien fichier survit à un échec.

## Diapositive 6 - Bilan, limites et transparence

**Titre :** Ce que la soutenance démontre

**Sous-titre :** Un socle obligatoire maîtrisé, des limites assumées

**Texte à afficher :**

- Les 6 fonctionnalités obligatoires sont démontrées hors ligne sur des données inédites.
- La CLI est le parcours de référence ; Flask est une valeur ajoutée facultative.
- Limites : supervision simulée, aucune cible réelle, une seule instance écrivaine, déduplication limitée aux règles définies.
- Les tests et la documentation permettent de relier règles, code et résultat.
- L'assistance IA est déclarée dans `docs/transparence-ia.md`; les membres humains défendent personnellement leur compréhension.

**Visuel conseillé :** flux simple `données -> moteur -> alertes/incidents -> rapports`, avec pictogramme de coche pour « hors ligne » et pictogramme de limite pour « TCP non implémenté ».

**Notes - tous, 18:00-20:00 :**

- A : validation des entrées et CLI commune.
- B : simulation explicite et reproductible.
- C : règles de détection expliquées par les tests de limite.
- D : persistance et rapports, puis rappel de la transparence IA.

Conclusion à dire ensemble : « Nous pouvons relier chaque résultat montré à une fonction et à un test, et nous savons aussi décrire les limites de Sentinel. »
