# 02 — Membre A : inventaire, configuration et interface en ligne de commande

CDC §8 : « Membre A — Inventaire et CLI : validation des données, configuration, commandes. »
Comme chaque membre, A doit aussi comprendre **tout** le projet (CDC §8) et pouvoir expliquer un code qu'il n'a
pas écrit (CDC §12).

## 1. Objectifs

À la fin de cette fiche, A sait :
1. expliquer comment un fichier JSON **ou** CSV devient une liste de `Machine` valides + une liste d'`Anomaly` ;
2. expliquer pourquoi une machine invalide **n'arrête pas** le programme ;
3. montrer où sont lus les seuils et chemins (`config.json`) et ce qui se passe si le fichier manque ;
4. expliquer le parcours d'une commande : `main.py` → `commandes.py` → module métier → affichage ;
5. expliquer les codes de sortie (0, 1, 2, 3, 130).

## 2. Fichiers

| Fichier | Rôle |
|---|---|
| `src/inventory.py` | F1 : lecture et validation de l'inventaire |
| `src/config.py` | lecture et validation de `config.json` |
| `main.py` | arguments (`argparse`), menu, codes de sortie |
| `src/commandes.py` | les 5 traitements partagés par le menu et les commandes (A en est le responsable « CLI ») |
| `src/affichage.py` | tableaux, couleurs, bannière |
| `data/inventory.json`, `data/inventory.csv`, `config.json` | données et configuration de démonstration |
| `tests/test_inventory.py`, `tests/test_config.py`, `tests/test_cli.py`, `tests/test_affichage.py` | tests |

## 3. Fonctions principales

| Fonction | Fichier (ligne) | Entrée → sortie | Erreur levée |
|---|---|---|---|
| `load_inventory(path, default_timeout_seconds)` | `inventory.py` (36) | chemin → `InventoryResult(machines, anomalies)` | `InventoryError` (fichier absent, JSON invalide, extension inconnue) |
| `is_valid_ipv4(value)` | `inventory.py` (60) | texte → `bool` | — |
| `filter_by_environment(machines, environment)` | `inventory.py` (71) | liste → liste filtrée | — |
| `_records_from_csv(text, path)` | `inventory.py` (94) | texte CSV → liste de dictionnaires « machine » | `InventoryError` (colonne manquante) |
| `_validate(records, source, default_timeout)` | `inventory.py` (127) | dictionnaires → `InventoryResult` | — (rejets = anomalies) |
| `_parse_service(raw, default_timeout)` | `inventory.py` (180) | dict → `(Service, "")` ou `(None, raison)` | — |
| `load_config(path)` | `config.py` (73) | chemin → `AppConfig` | `ConfigError` |
| `parse_config(data, base_dir, config_path)` | `config.py` (99) | dict → `AppConfig` | `ConfigError` (clé fautive nommée) |
| `_resolve_path(value, key, base_dir)` | `config.py` (236) | texte → `Path` absolu | `ConfigError` |
| `build_parser()` | `main.py` (89) | — → `ArgumentParser` | — |
| `run_menu(config, input_func, color)` | `main.py` (139) | boucle du menu → code de sortie | — (toutes les erreurs sont attrapées) |
| `main(argv, input_func)` | `main.py` (188) | arguments → code de sortie | — |
| `run_inventory(config, options, out)` | `commandes.py` (58) | affiche l'inventaire → 0 | `InventoryError` remontée à `main` |

## 4. Extraits de code commentés

> Extraits de code : copiés du dépôt (v1.2.1) ; `...` signale une partie coupée. Toujours relire le passage complet dans le fichier.

### 4.1 Lire le fichier : JSON et CSV convergent (`src/inventory.py`, l. 42-57)

```python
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

- `Path(path)` : accepte un texte ou un `Path` (module `pathlib`).
- `is_file()` : on vérifie **avant** d'ouvrir → message clair au lieu d'une trace Python.
- `encoding="utf-8-sig"` : accepte un fichier avec BOM (Bloc-notes Windows) — anomalie ANO-P0-002 corrigée.
- `raise … from exc` : on transforme une erreur technique (`OSError`) en erreur **métier** (`InventoryError`)
  en gardant la cause.
- Les deux formats produisent la **même** liste `records` ; la validation `_validate` est donc écrite **une seule fois**.

### 4.2 CSV : une ligne par service (`inventory.py`, l. 104-119)

```python
machines: dict[tuple[str, str, str, str], dict[str, Any]] = {}
for line_number, row in enumerate(reader, start=2):  # ligne 1 = en-tête
    row = {key: (value or "").strip() for key, value in row.items() if key is not None}
    key = (row["machine_id"], row["name"], row["ip"], row["environment"])
    if key not in machines:
        machines[key] = {
            "id": row["machine_id"], "name": row["name"], "ip": row["ip"],
            "environment": row["environment"], "services": [], "_line": line_number,
        }
    machine = machines[key]
    # Ligne sans service (machine déclarée sans service) : les trois colonnes sont vides.
    if row["service_name"] or row["port"] or row["timeout"]:
        machine["services"].append(
            {"name": row["service_name"], "port": row["port"], "timeout": row["timeout"] or None}
        )
```

- Un CSV est « plat » : une machine à 3 services occupe 3 lignes. On **regroupe** les lignes de la même machine.
- La clé du regroupement est le **quadruplet** (id, nom, IP, environnement). C'est la correction de l'anomalie
  réelle **ANO-DEV-001** : avant, la clé était l'id seul, et un doublon d'id « absorbait » la machine valide.
- `enumerate(reader, start=2)` : numéro de ligne lisible (la ligne 1 est l'en-tête) pour les anomalies.
- `(value or "").strip()` : une cellule absente (`None`) devient une chaîne vide.

### 4.3 Valider sans s'arrêter (`inventory.py`, l. 131-176, extrait)

```python
def reject(location: str, code: str, reason: str) -> None:
    result.anomalies.append(Anomaly(source, location, reason, code))

for location, record in records:
    ...
    missing = [name for name in MACHINE_FIELDS if not _is_filled(record.get(name))]
    if missing:
        reject(label, "MISSING_FIELD", f"champ(s) manquant(s) ou vide(s) : {', '.join(missing)}")
        continue
    if not is_valid_ipv4(record["ip"]):
        reject(label, "INVALID_IP", f"adresse IPv4 invalide : {record['ip']}")
        continue
    ...
    machine_id = str(record["id"]).strip()
    if machine_id in seen_ids:
        reject(label, "DUPLICATE_ID", f"identifiant déjà utilisé : {machine_id}")
        continue
    seen_ids.add(machine_id)
    result.machines.append(Machine(machine_id, ..., environment, tuple(services)))
```

- `reject` est une **fonction locale** : elle « voit » `result` et `source` (fermeture).
- `continue` : on passe à la machine suivante → **le traitement n'est jamais interrompu** (exigence F1).
- `record.get(name)` renvoie `None` si la clé manque (pas de `KeyError`).
- Le contrôle de doublon est fait **en dernier** : seule une machine **valide** réserve son identifiant
  (test `test_t03b_invalid_first_occurrence_does_not_block_the_id`).
- `set` (`seen_ids`) : recherche « déjà vu ? » en temps constant.

### 4.4 Un service invalide est rejeté seul (`inventory.py`, l. 187-197)

```python
port = _to_int(raw.get("port"))
if port is None or not 1 <= port <= 65535:
    return None, f"port invalide : {raw.get('port')} (attendu entre 1 et 65535)"
```

`1 <= port <= 65535` est une **comparaison chaînée** Python. Le port 70000 du jeu de données produit
`INVALID_SERVICE` ; si la machine n'a plus aucun service valide → `NO_VALID_SERVICE` (machine rejetée).

### 4.5 Configuration : la clé fautive est nommée (`config.py`, l. 219-225 et 236-245)

```python
def _require_int(value: Any, key: str, minimum: int, maximum: int) -> int:
    # bool est une sous-classe de int en Python : on l'exclut explicitement.
    if isinstance(value, bool) or not isinstance(value, int):
        raise ConfigError(f"{key} : entier attendu, reçu {_describe(value)}")
    if not minimum <= value <= maximum:
        raise ConfigError(f"{key} : valeur {value} hors limites (attendu entre {minimum} et {maximum})")
    return value
```

- Piège Python : `isinstance(True, int)` vaut `True`. Sans le test `bool`, `"failure_threshold": true` passerait
  pour 1.
- Le message contient la clé (`detection.r1.failure_threshold`) : l'utilisateur sait **où** corriger.

```python
candidate = Path(raw).expanduser()
if not candidate.is_absolute():
    candidate = base_dir / candidate
return candidate.resolve()
```

Un chemin relatif est résolu par rapport au **dossier du fichier de configuration** (pas du dossier courant) :
`python main.py --config donnees_inedites/config.json` trouve `inventaire.csv` **à côté** de ce config.

### 4.6 Le point d'entrée et les codes de sortie (`main.py`, l. 188-217)

```python
def main(argv: list[str] | None = None, input_func: Callable[[str], str] = input) -> int:
    args = build_parser().parse_args(argv)          # arguments invalides → argparse sort avec le code 2
    ...
    try:
        try:
            config = load_config(args.config)
        except ConfigError as exc:
            print(f"Erreur de configuration : {exc}", file=sys.stderr)
            return EXIT_ERROR                        # 1
        if args.command is None:
            return run_menu(config, input_func, color)
        ...
        return run_feature(feature, config, options_from_args(args, color), out)
    except SentinelError as exc:                     # erreur prévue → 1
        ...
    except KeyboardInterrupt:                        # Ctrl+C → 130
        ...
    except Exception as exc:                         # filet de sécurité → 1, sans trace Python
        ...

if __name__ == "__main__":
    configure_output_encoding()
    sys.exit(main())
```

- `argv=None` et `input_func=input` sont des **paramètres injectables** : les tests appellent
  `main(["inventory"])` et remplacent le clavier par une liste de réponses (`tests/test_cli.py`, `scripted_input`).
- L'ordre des `except` compte : du plus précis (`SentinelError`) au plus général (`Exception`).
- `if __name__ == "__main__"` : ce bloc ne s'exécute que si on lance `python main.py`, pas lors d'un `import main`
  (support S3 §1).

### 4.7 Un seul catalogue pour le menu et les commandes (`main.py`, l. 54-70)

```python
FEATURES = (Feature("1", "inventory", "Charger et valider l'inventaire", "src/inventory.py"), ...)
HANDLERS = {"inventory": commandes.run_inventory, "supervision": commandes.run_supervision, ...}
```

`HANDLERS` est un **dictionnaire de fonctions** : le menu (`1`) et la commande (`inventory`) appellent la même
fonction. Test : `test_menu_and_commands_share_the_same_catalogue`.

## 5. Notions Python à maîtriser

`pathlib.Path`, `json.loads`, `csv.DictReader`, `ipaddress.IPv4Address`, dictionnaires et ensembles,
compréhensions de liste, `enumerate(start=…)`, `tuple` comme clé de dictionnaire, fonctions locales, `try/except/raise from`,
exceptions personnalisées (héritage de `SentinelError`), `dataclass(frozen=True)`, `argparse` (sous-commandes,
`choices`, groupe mutuellement exclusif), `sys.exit`, `if __name__ == "__main__"`, `isinstance` et le piège `bool`/`int`.

## 6. Commandes à savoir taper

```bash
python main.py --version
python main.py                                         # menu
python main.py inventory
python main.py inventory --environment test
python main.py --config donnees_inedites/config.json inventory
python main.py --config inexistant.json inventory ; echo $?      # 1 (PowerShell : $LASTEXITCODE)
python main.py commande-inconnue ; echo $?                       # 2 (argparse)
python -m unittest tests.test_inventory -v
python -m unittest tests.test_config -v
```

## 7. Tests à connaître (au moins 3)

| Test | Type | Ce qu'il prouve |
|---|---|---|
| `tests/test_inventory.py` `ValidationTest.test_t03b_invalid_first_occurrence_does_not_block_the_id` | limite | une 1re occurrence **invalide** ne bloque pas l'identifiant |
| `ValidationTest.test_t05_port_bounds` | limite | 0 et 65536 refusés, 1 et 65535 acceptés |
| `ValidationTest.test_t06_missing_field_rejects_machine_and_processing_continues` | erreur | rejet sans interruption |
| `FileErrorsTest.test_t08_invalid_json` | erreur | JSON invalide → `InventoryError` avec ligne/colonne |
| `FileErrorsTest.test_csv_same_id_with_other_attributes_is_a_duplicate` | non-régression | ANO-DEV-001 |
| `tests/test_config.py` `ConfigValidationTest.test_threshold_boolean_rejected` | erreur | piège `bool`/`int` |
| `tests/test_cli.py` `ConfigErrorsTest.test_missing_config_gives_clear_error_and_exit_1` | CLI | code de sortie 1 |
| `tests/test_cli.py` `UnseenDataTest.test_expected_results` | intégration | jeu inédit sans modifier le code |

Lancer un test seul : `python -m unittest tests.test_inventory.ValidationTest.test_t05_port_bounds -v`.

## 8. Démonstration à préparer (2 min)

1. `python main.py --config donnees_inedites/config.json inventory` → 4 machines valides, 6 anomalies
   (doublon M02, IP `192.168.300.1`, port 70000, nom manquant, environnement `preprod`).
2. `… inventory --environment production` → 3 machines.
3. Montrer **dans le code** la ligne du `continue` (`inventory.py` l. 146) et expliquer pourquoi le programme continue.
4. Montrer `config.json` → `detection.r1.failure_threshold`, et dire : « le code ne contient aucun seuil ».

## 9. Anomalie relevée pendant l'audit : ANO-AUDIT-002 (corrigée en v1.2.1)

| Champ | Valeur |
|---|---|
| Titre | un port CSV écrit avec un chiffre Unicode (`²`) arrête tout l'inventaire |
| Fichier / lignes | `src/inventory.py` `_to_int` (l. 212-213 en v1.2.1) ; même cause : `src/commandes.py` l. 259 et 267 |
| Entrée | `inv.csv` : `m1,web,192.0.2.1,production,http,80,` puis `m2,db,192.0.2.2,test,sql,²,` |
| Attendu (F1) | `m2` rejetée (`INVALID_SERVICE`), `m1` conservée, code 0 |
| Obtenu | `Erreur inattendue (ValueError) : invalid literal for int() with base 10: '²'`, code 1, **aucune** machine |
| Cause | `"²".isdigit()` vaut `True` (caractère « chiffre » Unicode) mais `int("²")` lève `ValueError` |
| Impact | CLI : pas de trace (filet de sécurité), mais traitement interrompu ; web : erreur 500 générique et un fichier importé reste orphelin dans `out/web/imports/fichiers/` |
| Gravité | moyenne (entrée exotique ; aucune donnée perdue) |
| Correction (v1.2.1) | `value.strip().isascii() and value.strip().isdigit()` ; `ref.isascii() and ref.isdigit()` dans `commandes.py` ; côté web, `imports.importer` supprime le fichier si la validation échoue de façon imprévue |
| Tests de non-régression | `ValidationTest.test_t05d_port_written_as_text_csv` et `test_t05e_port_written_as_text_json` (22, 443 valides ; 70000, 0, -1, `²`, vide, `abc` invalides ; l'autre machine reste chargée) ; `test_cli` : `test_unicode_digit_reference_gives_clear_error` ; `test_web` : `test_unicode_digit_port_gives_anomaly_not_error_500`, `test_unexpected_validation_error_leaves_no_orphan_file` |
| Vérification | chaque test **échouait avant** la correction et **réussit après** ; 223 tests OK avec Flask, 180 + 43 ignorés sans Flask |
| Résultat après correction | `Machines valides : 1` + anomalie `INVALID_SERVICE` « port invalide : ² », code 0 |
| Limite | un port écrit en chiffres non latins (« ٣ ») est désormais refusé, alors qu'il était accepté |

C'est un très bon exemple de « ticket d'anomalie » (support S3 §5) à présenter à l'oral.

## 10. Questions et exercices

- 10 questions avec réponses : [`09-QUESTIONS-SOUTENANCE.md`](09-QUESTIONS-SOUTENANCE.md) §A.
- Exercices : [`10-EXERCICES-PRATIQUES.md`](10-EXERCICES-PRATIQUES.md) A1 à A3 (corrections séparées dans `11`).

## 11. Check-list de A

- [ ] Je sais lancer le menu, chaque commande et `--config`.
- [ ] Je sais dire ce que fait chaque ligne de `load_inventory` (l. 42-57).
- [ ] Je sais expliquer `continue` dans `_validate` et la règle des doublons (1re occurrence **valide**).
- [ ] Je sais expliquer ANO-DEV-001 et ANO-AUDIT-002 (cause, correction, test avant / après).
- [ ] Je sais expliquer les codes de sortie 0 / 1 / 2 / 3 / 130.
- [ ] Je sais expliquer pourquoi `bool` est exclu dans `_require_int`.
- [ ] Je sais lancer et **expliquer** un test de `test_inventory.py`.
- [ ] Je connais aussi le parcours complet d'une donnée (fiche `06`).
