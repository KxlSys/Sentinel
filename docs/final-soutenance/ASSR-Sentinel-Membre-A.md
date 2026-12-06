# Membre A - inventaire, configuration et CLI

**Responsabilité officielle :** validation des données, inventaires CSV et JSON, configuration, commandes Python, menu interactif et gestion des erreurs. Le nom de l'étudiant est à compléter uniquement dans la documentation autorisée.

> Pré-requis : lire d'abord `ASSR-Sentinel-Guide-Commun.md`. Ensuite, ce dossier est autonome pour préparer la partie A.

## 1. Périmètre à présenter

Le membre A explique comment Sentinel transforme un fichier d'inventaire en objets Python fiables, même si certaines entrées sont incorrectes. Il explique aussi que `config.json` est lu une seule fois et que la CLI propose le menu et les commandes. Son idée directrice : **valider tôt, signaler précisément, continuer quand c'est possible**.

## 2. Fichiers Python concernés

| Fichier | Rôle |
|---|---|
| `src/inventory.py` | lit JSON/CSV, valide les machines et les services |
| `src/config.py` | lit et valide `config.json`, résout les chemins |
| `main.py` | point d'entrée, arguments, menu, codes de sortie |
| `src/commandes.py` | orchestration de l'inventaire et affichage |
| `src/affichage.py` | tableaux et messages console |
| `src/models.py` | objets `Machine`, `Service`, `InventoryResult`, `Anomaly` |

Les données de démonstration sont `data/inventory.json`, `data/inventory.csv` et `config.json`. Le jeu inédit est `donnees_inedites/inventaire.csv` avec `donnees_inedites/config.json`.

## 3. Fonctions à maîtriser

| Fonction | Question à laquelle elle répond |
|---|---|
| `inventory.load_inventory` | Quel lecteur utiliser selon l'extension et que renvoyer ? |
| `_records_from_json`, `_records_from_csv` | Comment ramener JSON et CSV à une même forme ? |
| `_validate` | Dans quel ordre valider une machine et ses services ? |
| `_parse_service`, `_to_int`, `is_valid_ipv4` | Comment éviter les ports et IP incorrects ? |
| `config.load_config`, `_resolve_path`, `_parse_rule` | Comment obtenir une configuration sûre et portable ? |
| `main.build_parser`, `run_menu`, `run_feature`, `main` | Comment le menu et les commandes partagent-ils le même traitement ? |
| `commandes.run_inventory` | Comment passer des objets validés à un tableau CLI ? |

## 4. Extraits du code réel et explications simples

### Un seul point d'entrée pour JSON et CSV - `src/inventory.py`

```python
def load_inventory(path: Path, default_timeout_seconds: float) -> InventoryResult:
    path = Path(path)
    if not path.is_file():
        raise InventoryError(f"fichier d'inventaire introuvable : {path}")
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        raise InventoryError(f"lecture impossible de {path} : {exc}") from exc

    suffix = path.suffix.lower()
    if suffix == ".json":
        records = _records_from_json(text, path)
    elif suffix == ".csv":
        records = _records_from_csv(text, path)
    else:
        raise InventoryError(f"extension « {suffix} » non prise en charge (attendu .json ou .csv) : {path}")
    return _validate(records, path.name, default_timeout_seconds)
```

`Path` évite de manipuler les chemins comme de simples textes. Après lecture, JSON et CSV deviennent `records`, puis passent tous deux par `_validate`. Les règles ne sont donc pas dupliquées.

### Une ligne CSV représente un service - `src/inventory.py`

```python
machines: dict[tuple[str, str, str, str], dict[str, Any]] = {}
for line_number, row in enumerate(reader, start=2):
    row = {key: (value or "").strip() for key, value in row.items() if key is not None}
    key = (row["machine_id"], row["name"], row["ip"], row["environment"])
    if key not in machines:
        machines[key] = {
            "id": row["machine_id"], "name": row["name"], "ip": row["ip"],
            "environment": row["environment"], "services": [], "_line": line_number,
        }
    machine = machines[key]
    if row["service_name"] or row["port"] or row["timeout"]:
        machine["services"].append(
            {"name": row["service_name"], "port": row["port"], "timeout": row["timeout"] or None}
        )
```

Le dictionnaire `machines` sert de regroupement temporaire. Sa clé contient l'identité complète de la machine. Plusieurs lignes contenant cette même identité créent une seule machine avec plusieurs services. `enumerate(..., start=2)` conserve le numéro de ligne utile dans une anomalie.

### La validation garde les données utilisables - `src/inventory.py`

```python
services = []
for number, raw_service in enumerate(record["services"], start=1):
    service, problem = _parse_service(raw_service, default_timeout)
    if service is None:
        reject(label, "INVALID_SERVICE", f"service #{number} rejeté : {problem}")
    else:
        services.append(service)
if not services:
    reject(label, "NO_VALID_SERVICE", "aucun service valide : machine rejetée")
    continue

machine_id = str(record["id"]).strip()
if machine_id in seen_ids:
    reject(label, "DUPLICATE_ID", f"identifiant déjà utilisé : {machine_id}")
    continue
seen_ids.add(machine_id)
result.machines.append(
    Machine(machine_id, str(record["name"]).strip(), record["ip"], environment, tuple(services))
)
```

Un service erroné n'élimine pas automatiquement toute la machine. En revanche, une machine sans service valide est rejetée. Le test de doublon arrive après les autres validations : une première occurrence invalide ne bloque pas une occurrence ultérieure valide du même identifiant.

### La CLI partage la même logique - `main.py`

```python
FEATURES: tuple[Feature, ...] = (
    Feature("1", "inventory", "Charger et valider l'inventaire", "src/inventory.py"),
    Feature("2", "supervision", "Exécuter la supervision simulée", "src/supervision.py"),
    Feature("3", "analyze", "Analyser les journaux SSH", "src/logs.py"),
    Feature("4", "incidents", "Consulter et gérer les incidents", "src/incidents.py"),
    Feature("5", "report", "Exporter les rapports", "src/rapports.py"),
)

HANDLERS: dict[str, Handler] = {
    "inventory": commandes.run_inventory,
    "supervision": commandes.run_supervision,
    "analyze": commandes.run_analyze,
    "incidents": commandes.run_incidents,
    "report": commandes.run_report,
}
```

`FEATURES` contient l'information visible dans le menu. `HANDLERS` associe le nom de commande à la fonction qui travaille réellement. Ainsi, le choix menu `1` et `python main.py inventory` finissent sur la même fonction métier.

## 5. Notions Python à maîtriser

- `Path` : chemin de fichier portable et test `is_file()`.
- `dict`, `list`, `set` : regroupement CSV, services, identifiants déjà vus.
- `for`, `enumerate`, compréhension de liste : parcours et comptage de données.
- `try` / `except` / `raise` : transformer une erreur technique en message métier clair.
- dataclass et type hints : décrire les objets échangés entre modules.
- `argparse` : arguments de ligne de commande et validation des choix.

## 6. Parcours des données

```text
config.json -> load_config -> AppConfig.inventory_path
    -> load_inventory -> lecteur JSON ou CSV -> records communs
    -> _validate -> Machine + Service + Anomaly
    -> run_inventory -> tableau CLI et bilan
```

Les chemins relatifs du fichier de configuration sont résolus depuis le dossier qui contient cette configuration. La même commande fonctionne donc même si elle est lancée depuis un autre répertoire.

## 7. Tests automatisés à présenter

```powershell
python -m unittest tests.test_inventory -v
python -m unittest tests.test_config -v
python -m unittest tests.test_inventory.ValidationTest.test_t03b_invalid_first_occurrence_does_not_block_the_id -v
python -m unittest tests.test_inventory.ValidationTest.test_t05_port_bounds -v
python -m unittest tests.test_cli.ConfigErrorsTest.test_missing_config_gives_clear_error_and_exit_1 -v
```

À expliquer : le premier test ciblé prouve la règle « première occurrence valide », le second couvre les bornes `1..65535`, le troisième contrôle l'erreur lisible et le code de sortie pour une configuration absente.

## 8. Questions possibles du professeur

1. Pourquoi CSV et JSON utilisent-ils ensuite la même validation ?
2. Quelle différence entre une anomalie et une erreur qui arrête la commande ?
3. Pourquoi vérifier le doublon après l'IP et les services ?
4. Pourquoi `True` doit-il être refusé là où un entier est attendu ?
5. Que produit un port `70000` ?
6. Pourquoi les chemins sont-ils relatifs au fichier `config.json` ?
7. Quel avantage apporte `argparse` ?
8. Comment le menu et une commande non interactive évitent-ils de dupliquer le code ?

Les réponses développées sont dans `ASSR-Sentinel-Questions-Soutenance.md`.

## 9. Exercices pratiques à faire avant les corrections

- A1 : expliquer, ligne par ligne, comment le CSV regroupe trois services sous une seule machine.
- A2 : prévoir les anomalies pour une IP invalide, un port à `70000` et un identifiant dupliqué.
- A3 : écrire sur papier le résultat de `filter_by_environment` pour une liste de trois machines.
- A4 : lancer l'inventaire du jeu inédit et rapprocher une anomalie affichée du fichier source.

Les énoncés complets sont dans `ASSR-Sentinel-Exercices.md`. Ne lire `ASSR-Sentinel-Corrections-Exercices.md` qu'après avoir cherché.

## 10. Partie individuelle de la démonstration - 2 minutes

| Élément | Contenu |
|---|---|
| Ce que je présente | entrée de données, validation et même traitement via menu/commande |
| Commande | `python main.py --no-color inventory` |
| Fichier à montrer | `src/inventory.py` puis `main.py` |
| Fonction à expliquer | `load_inventory`, puis le bloc `FEATURES` / `HANDLERS` |
| Résultat attendu | tableau des machines, nombre de services et anomalies éventuelles |
| Test à présenter | `ValidationTest.test_t03b_invalid_first_occurrence_does_not_block_the_id` |
| Question de relance | « Pourquoi ne pas arrêter au premier mauvais service ? » |

Ne pas modifier le code de production pendant cette étape. Si une variation est demandée, travailler dans une copie temporaire des données et expliquer le résultat avant de la supprimer.

## 11. Checklist de compréhension

- [ ] Je peux suivre une ligne CSV jusqu'à un objet `Service`.
- [ ] Je distingue le rejet d'un service du rejet d'une machine.
- [ ] Je sais expliquer l'ordre des validations et les doublons.
- [ ] Je sais lancer la commande et le test ciblé sans Internet.
- [ ] Je sais expliquer `FEATURES` et `HANDLERS` sans dire qu'il existe deux implémentations.
- [ ] J'ai lu les parties B, C et D du guide commun et sais les situer dans le parcours global.
