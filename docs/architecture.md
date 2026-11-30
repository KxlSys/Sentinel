# Architecture — ASSR Sentinel

> État : P0-GATE. Ce document décrit l'architecture **cible** ;
> la colonne « État » indique ce qui existe réellement. Décisions : [`decisions.md`](decisions.md).

## 1. Principes

- **Application locale en ligne de commande**, Python ≥ 3.11, bibliothèque standard uniquement.
- **Hors ligne** : aucune fonctionnalité obligatoire n'utilise le réseau. La supervision lit un fichier de scénarios.
- **Un module = une responsabilité.** Les modules métier ne se connaissent pas entre eux ; seul `main.py` les assemble.
- **Données en entrée → structures `models.py` → traitements → exports.** Aucune donnée n'est lue dans un module qui ne la possède pas.
- **Erreurs prévues = exceptions métier** (`exceptions.py`), affichées proprement par `main.py`.
  **Données invalides isolées = anomalies** (`models.Anomaly`) : elles sont comptées et rapportées, sans arrêter le traitement.
- **Aucun seuil métier dans le code** : N, M, gravités et chemins viennent de `config.json`.

## 2. Modules et responsabilités

| Module | Responsabilité | Membre | État |
|---|---|---|---|
| `main.py` | Point d'entrée : arguments, menu interactif **et** commandes (`inventory`, `supervision`, `analyze`, `incidents`, `report`), affichage, gestion des erreurs et codes de sortie | A | Routage en place ; fonctions 1-5 signalées « NON IMPLÉMENTÉ » (code 3) |
| `web/` (v1.1, facultatif) | Interface web Flask : `app.py` (routes, sécurité), `services.py` (appels au moteur, données des graphiques), gabarits Jinja2 et CSS ; n'est importé par aucun module de `src/` | — | **Implémenté et testé** (`tests/test_web.py`) |
| `src/commandes.py` | Les 5 traitements appelés par le menu et les commandes : chargement des données via les modules métier, affichage (seul module de `src/` autorisé à utiliser `print` / `input`) | A | **Implémenté et testé** |
| `src/affichage.py` | Mise en forme texte : bannière, tableaux alignés, statuts, couleurs ANSI facultatives (jamais si sortie redirigée ou `NO_COLOR`) | A | **Implémenté et testé** |
| `src/config.py` | Lecture et validation de `config.json`, résolution des chemins → `AppConfig` | A | **Implémenté et testé** |
| `src/models.py` | Énumérations et dataclasses partagées ; table des transitions d'incident | A (relu par tous) | **Implémenté** (données uniquement) |
| `src/exceptions.py` | Exceptions métier (`SentinelError` et dérivées) | A | **Implémenté** |
| `src/inventory.py` | F1 : chargement JSON/CSV, validation, anomalies, filtre par environnement | A | Contrat seulement |
| `src/supervision.py` | F2 : lecture des scénarios, association aux services, bilans | B | Contrat seulement |
| `src/logs.py` | F3 : parsing SSH, statistiques, top 3, règles R1/R2 | C | Contrat seulement |
| `src/incidents.py` | F4/F5 : alertes, incidents, transitions, persistance JSON atomique | D | Contrat seulement |
| `src/rapports.py` | F5 : exports CSV / JSON / TXT, résumé console | D | Contrat seulement |

## 3. Dépendances autorisées

```text
                main.py
   ┌──────┬────────┼─────────┬──────────┬──────────┐
   ▼      ▼        ▼         ▼          ▼          ▼
config inventory supervision logs   incidents ◄── rapports
   │      │        │         │          │          │
   └──────┴────────┴────┬────┴──────────┴──────────┘
                        ▼
              models     exceptions
```

| Module | Peut importer (modules du projet) |
|---|---|
| `exceptions`, `models` | aucun |
| `affichage` | `models` |
| `config`, `inventory`, `supervision`, `logs`, `incidents` | `models`, `exceptions` |
| `rapports` | `models`, `exceptions`, `incidents` (pour `write_json_atomic`) |
| `main.py` | tous |

Cette règle est **vérifiée automatiquement** par `tests/test_architecture.py` : un import non autorisé fait échouer la CI. Conséquence : aucune dépendance circulaire possible.

Autres règles vérifiées par ce même fichier de tests (support S3, §1) :

- aucun `print()` ni `input()` dans `src/` : la logique métier ne dialogue pas avec l'utilisateur ;
- importer `main` ou un module de `src/` n'affiche rien (pas d'effet de bord à l'import) ;
- `main.py` n'exécute rien hors du bloc `if __name__ == "__main__":` ;
- aucun module ne porte le nom d'un module standard (`json.py`, `socket.py`, `logging.py`…) ;
- la version de `pyproject.toml` est identique à `src.__version__`.

`logs.py` ne lit pas la configuration : il reçoit un `RuleConfig` (défini dans `models.py`). Ainsi chaque membre peut tester son module sans `config.json`.

## 4. Flux principal (cible)

```text
config.json ──► config.load_config ──► AppConfig
                                         │
inventory.json/csv ──► inventory.load_inventory ──► machines + anomalies
scenarios.json ──► supervision.load_scenarios ──► supervision.run_simulation ──► SupervisionReport
ssh.log (1..n) ──► logs.parse_files ──► événements ──► detect_r1 / detect_r2 ──► alertes
alertes ──► incidents.merge_alerts / create_incident_from_alert ──► out/alerts.json, out/incidents.json
tout ──► rapports ──► out/*.csv, out/*.json, out/*.txt + résumé console
```

## 5. Choix d'architecture (Phase 0) et écarts par rapport à l'arborescence demandée

| Choix | Justification |
|---|---|
| Ajout de `tests/test_cli.py`, `tests/test_models.py`, `tests/test_architecture.py`, `tests/_helpers.py` | Tester ce qui est réellement implémenté en Phase 0 (menu, modèles, règles de dépendances, données) sans écrire de faux tests dans les fichiers des modules non implémentés. |
| Ajout de `.gitattributes` | Fins de ligne LF identiques sous Windows/Linux/macOS (équipe mixte). |
| Clés `logs.default_year` et `detection.rX.severity` ajoutées à `config.json` | Les journaux syslog n'ont pas d'année ; la gravité des alertes ne doit pas être codée en dur. |
| `write_json_atomic` placé dans `incidents.py` (utilisé aussi par `rapports.py`) | Éviter un module supplémentaire pour une seule fonction. |
| Fuseaux : `"UTC"` ou décalage `"+HH:MM"` uniquement | `zoneinfo` exige le paquet externe `tzdata` sous Windows. |
| Chemins relatifs résolus depuis le dossier de `config.json` | Même comportement quel que soit le répertoire de lancement. |
| Ajout de `src/affichage.py` et `tests/test_affichage.py` (P0-FINAL) | Direction visuelle de la CLI (bannière, tableaux, couleurs facultatives) séparée de la logique ; aucune dépendance externe. |
| Ajout de `.vscode/launch.json` et `.vscode/settings.json` (P0-FINAL) | Débogage pédagogique (support S3 §4), configurations portables. |
| Mode commandes en plus du menu (P0-FINAL) | Codes de sortie non nuls exigés par le CDC §6 ; même catalogue de fonctionnalités que le menu. |
