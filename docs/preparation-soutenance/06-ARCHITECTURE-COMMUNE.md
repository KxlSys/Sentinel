# 06 — Architecture commune (à connaître par les 4 membres)

CDC §8 : « Cette répartition ne dispense personne de comprendre le projet complet. »
Support S3 §6 : « Chaque membre doit […] comprendre le parcours d'une donnée depuis son import jusqu'au rapport. »

## 1. Schéma fidèle des dépendances

Les flèches signifient « importe ». Ces règles sont **vérifiées automatiquement** par
`tests/test_architecture.py` (`ALLOWED_INTERNAL_IMPORTS`, l. 27-41).

```text
                         main.py  (argparse, menu, codes de sortie)
                            │
                            ▼
                    src/commandes.py  (seul module de src/ avec print / input)
          ┌──────────┬──────┴─────┬───────────┬────────────┬──────────┐
          ▼          ▼            ▼           ▼            ▼          ▼
     config.py  inventory.py supervision.py logs.py  incidents.py  affichage.py
       (A)         (A)          (B)         (C)         (D)           (A)
                                                         ▲
                                                    rapports.py (D)
          └──────────┴────────────┴───────────┴────────────┘
                                   ▼
                    models.py  +  exceptions.py   (n'importent rien du projet)

  Extension web (facultative) :  wsgi.py → web/app.py → web/routes.py → web/services.py ─┐
                                                                                        └─► mêmes modules src/
```

Conséquences :
- **pas de cycle** d'imports ; `models` et `exceptions` sont la base commune ;
- les modules métier (inventory, supervision, logs, incidents, rapports) **renvoient des données** et ne font
  **jamais** `print` ni `input` (test `test_business_modules_never_print_nor_ask_input`) ;
- le web n'a **aucune** règle métier propre : il appelle les mêmes fonctions que la CLI.

## 2. Parcours d'une donnée, de l'import au rapport

Exemple : la ligne `Nov 30 10:00:05 … Failed password for root from 203.0.113.10 …` du jeu inédit.

| Étape | Où | Ce qui se passe |
|---|---|---|
| 1 | `main.py` `main` (l. 188) | `python main.py --config donnees_inedites/config.json analyze` : `argparse` lit la commande |
| 2 | `config.py` `load_config` (l. 73) | lit et valide le JSON ; `logs.paths` devient une liste de `Path` absolus ; seuils → `RuleConfig` |
| 3 | `main.py` `run_feature` (l. 73) | `HANDLERS["analyze"]` → `commandes.run_analyze` |
| 4 | `logs.py` `parse_files` (l. 63) | la ligne devient un `SshEvent` (FAILURE, root, 203.0.113.10, date +01:00) |
| 5 | `logs.py` `detect_r1` (l. 132) | 5 échecs en moins de 10 min → `Alert` R1 `R1-eb7cfd8c7aedfbc1` |
| 6 | `incidents.py` `merge_alerts` / `save_alerts` | fusion sans doublon, écriture atomique dans `out/inedit/alerts.json` |
| 7 | `commandes.py` / `affichage.py` | tableau affiché ; code de sortie 0 |
| 8 | `incidents --convert 1` | `create_incident_from_alert` → `INC-0001` OPEN → `incidents.json` |
| 9 | `report` | `build_text_summary` + 3 exports : l'IP apparaît dans « IP suspectes » et dans `alertes-incidents.json` |

## 3. Notions transversales

### 3.1 Modules et imports

Un module = un fichier `.py`. `from . import inventory` (import **relatif** à l'intérieur du paquet `src`) ;
`from src.config import load_config` dans `main.py`. Un import **exécute** le code de niveau global du module :
c'est pourquoi aucun module n'a d'effet visible à l'import (test `test_imports_have_no_visible_side_effect`).
Aucun fichier ne porte le nom d'un module standard (`json.py`, `csv.py`…) : test
`test_no_module_shadows_the_standard_library` (piège signalé dans le support S3 §1).

### 3.2 `if __name__ == "__main__":`

`main.py` l. 215-217 et `wsgi.py` l. 18-19. Lancé directement, `__name__` vaut `"__main__"` → le bloc s'exécute ;
importé (par les tests), il ne s'exécute pas. Test : `test_main_runs_only_under_name_guard`.

### 3.3 Classes utilisées : `dataclass` et `enum`

```python
@dataclass(frozen=True)          # models.py l. 111
class Machine:
    machine_id: str
    name: str
    ip: str
    environment: Environment
    services: tuple[Service, ...] = ()
```

`@dataclass` écrit automatiquement `__init__`, `__repr__`, `__eq__`. `frozen=True` interdit la modification
(une `Machine` lue ne change plus). `Incident` n'est **pas** figé car son statut évolue.
`StrEnum` (Python 3.11+) : `IncidentStatus.OPEN == "OPEN"` ; une valeur inconnue → `ValueError`.
Le projet n'utilise **pas** d'héritage de classes métier, sauf pour les exceptions.

### 3.4 Exceptions

```text
Exception
 └─ SentinelError                      (src/exceptions.py)
     ├─ ConfigError, InventoryError, ScenarioError, LogFileError
     ├─ PersistenceError, ReportError
     └─ IncidentNotFoundError, AlertNotFoundError, InvalidTransitionError, DuplicateIncidentError
```

Règle du projet : **donnée invalide → anomalie** (on continue) ; **fichier inexploitable ou action impossible →
exception métier** (message clair, code 1) ; **imprévu → filet `except Exception`** (message, code 1, pas de trace).
`main.py` attrape `SentinelError` (l. 203) ; le menu l'attrape aussi et **continue** (l. 160).

### 3.5 JSON, CSV, TXT

| Format | Lecture | Écriture |
|---|---|---|
| JSON | `json.loads(path.read_text(encoding="utf-8-sig"))` (config, inventaire, scénario, sauvegardes) | `json.dump(…, ensure_ascii=False, indent=2)` via `write_json_atomic` |
| CSV | `csv.DictReader` (inventaire) | `csv.writer` + `newline=""` (rapport de supervision) |
| TXT | `read_text(errors="replace").splitlines()` (journaux) | `write_text` (`resume.txt`) |

`utf-8-sig` accepte les fichiers avec BOM (Windows). `newline=""` évite les lignes vides parasites dans un CSV sous Windows.

### 3.6 Dates et fuseaux

Toutes les dates manipulées sont **conscientes du fuseau** (`tzinfo`). Une date sans fuseau reçoit celui de
`logs.default_timezone` (`UTC` ou `+HH:MM`, `config.parse_timezone` l. 170). Les journaux syslog n'ont pas
d'année → `logs.default_year`. Sérialisation : `isoformat()` / `fromisoformat()`. Comparer des dates de fuseaux
différents est alors correct (même instant).

### 3.7 Séparation logique / affichage

| Couche | Modules | Peut afficher ? |
|---|---|---|
| Données | `models`, `exceptions` | non |
| Métier | `config`, `inventory`, `supervision`, `logs`, `incidents`, `rapports` | non (renvoie des objets) |
| Présentation | `affichage` (met en forme des textes) | non (renvoie des chaînes) |
| Interface | `commandes`, `main` (CLI) ; `web/` (navigateur) | oui |

Bénéfices : on teste le métier sans console ; la CLI et le web partagent le même moteur ;
`commandes.run_*` écrivent dans `out` (paramètre), ce qui permet aux tests de capturer la sortie.

### 3.8 Configuration

Un seul point d'entrée (`config.load_config`) ; aucun autre module ne lit `config.json` : ils reçoivent les
valeurs en paramètres (`RuleConfig`, chemins). Changer un seuil = changer le JSON (CDC §11).

## 4. Points d'architecture à savoir défendre

1. « Pourquoi `commandes.py` en plus de `main.py` ? » → le menu **et** les commandes appellent les mêmes
   traitements ; `main.py` ne fait que lire les arguments et choisir.
2. « Pourquoi des `dataclass` plutôt que des dictionnaires ? » → champs nommés et typés, erreurs détectées plus
   tôt, objets figés quand ils ne doivent pas changer.
3. « Pourquoi des anomalies plutôt que des exceptions pour les données ? » → CDC F1 : « ignorer proprement […]
   sans interrompre tout le traitement ».
4. « Que se passe-t-il si deux instances écrivent en même temps ? » → limite connue (README) : en CLI, une seule
   instance doit écrire ; en web, un verrou (`web/stockage.py`) sérialise les écritures d'un même processus.

## 5. Check-list commune

- [ ] Je sais dessiner le schéma ci-dessus de mémoire.
- [ ] Je sais raconter le parcours d'une donnée (§2) en 1 minute.
- [ ] Je sais expliquer `if __name__ == "__main__"`, `dataclass`, `StrEnum`, la hiérarchie d'exceptions.
- [ ] Je sais dire où sont lus les paramètres et ce qui se passe si `config.json` manque (code 1, message clair).
