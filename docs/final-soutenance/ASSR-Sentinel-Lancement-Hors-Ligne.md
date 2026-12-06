# Lancement hors ligne - ASSR Sentinel v1.2.1

Ce guide prépare une démonstration CLI sans accès Internet, sans Flask, sans White Devils et sans Tailscale. Il ne demande aucune installation de dépendance Python pour la CLI.

## 1. Prérequis

- Python 3.11 ou supérieur.
- Une copie complète du dépôt v1.2.1, extraite localement.
- Un terminal ouvert dans le dossier qui contient `main.py`.

La CLI utilise uniquement la bibliothèque standard Python, comme l'indique `pyproject.toml`. Flask et Waitress ne sont nécessaires que pour l'interface web facultative : ne pas chercher à les installer pendant une démonstration hors ligne.

## 2. Vérification minimale

Dans PowerShell ou un terminal équivalent :

```powershell
python --version
python main.py --version
python main.py --help
python main.py --no-color inventory
```

Résultat attendu : Python 3.11+ ; version `ASSR Sentinel 1.2.1` ; aide avec `inventory`, `supervision`, `analyze`, `incidents`, `report`; puis inventaire affiché sans erreur.

## 3. Lancer les tests hors ligne

```powershell
python -m unittest discover -s tests -v
```

Avec les dépendances web installées, la qualification v1.2.1 a exécuté 223 tests avec succès. Sans Flask, les tests de l'extension web peuvent être ignorés ; la CLI et ses tests restent utilisables sans paquet externe.

Pour un contrôle rapide avant l'oral :

```powershell
python -m unittest tests.test_inventory -v
python -m unittest tests.test_supervision -v
python -m unittest tests.test_logs -v
python -m unittest tests.test_incidents tests.test_rapports -v
```

## 4. Démonstration obligatoire, hors ligne

Utiliser une **copie de démonstration** du projet afin que les fichiers produits dans `out/` ne changent jamais la copie Git conservée pour la livraison.

```powershell
python main.py --config donnees_inedites/config.json --no-color inventory --environment production
python main.py --config donnees_inedites/config.json --no-color supervision
python main.py --config donnees_inedites/config.json --no-color analyze
python main.py --config donnees_inedites/config.json --no-color incidents
python main.py --config donnees_inedites/config.json --no-color report
```

Pour montrer le menu obligatoire, lancer aussi :

```powershell
python main.py --config donnees_inedites/config.json --no-color
```

Puis saisir `1`, observer l'inventaire et saisir `0`. Le menu et les commandes réutilisent le même catalogue de fonctionnalités.

## 5. Contenu recommandé de l'archive de remise hors ligne

Inclure :

- `main.py`, `src/`, `tests/`, `web/` (même si la web est facultative) ;
- `config.json`, `data/`, `donnees_inedites/`, `exemples_import/` ;
- `docs/`, dont `docs/final-soutenance/` et le PowerPoint existant ;
- `docs/exemples/` pour les rapports exemples ;
- `README.md`, `pyproject.toml`, `requirements.txt` et ce guide.

Exclure :

- `.venv/`, `venv/`, `__pycache__/`, fichiers temporaires et sorties de démonstration non voulues ;
- `.env`, clés SSH, fichiers `*.pem`, `*.key`, configurations privées et informations de serveur ;
- données personnelles qui ne seraient pas explicitement autorisées.

La liste d'exclusion de référence est `.gitignore`. Vérifier l'archive sur un second dossier local avec les commandes de la section 2 avant de la remettre.

## 6. Dépannage sans Internet

| Symptôme | Vérification | Réponse |
|---|---|---|
| `python` introuvable | `py --version` sous Windows, ou installer Python avant la séance | utiliser le PC de secours avec Python 3.11+ déjà disponible |
| fichier de configuration introuvable | être à la racine du projet ; vérifier `--config` | utiliser le chemin exact `donnees_inedites/config.json` |
| erreurs dans `out/` | confirmer qu'il s'agit d'une copie de démonstration | repartir d'une nouvelle copie, sans modifier `src/` |
| Flask indisponible | c'est normal pour la CLI | ne pas lancer la web ; poursuivre la démonstration CLI |
| réseau absent | aucune commande CLI n'en dépend | continuer hors ligne |

## 7. Règles de sécurité et de présentation

- Ne jamais entrer de clé, secret, adresse privée ou identifiant personnel dans les données de démonstration.
- Ne pas créer de compte, ne pas se connecter à White Devils et ne pas lancer de scan réseau.
- Ne pas committer les fichiers de `out/` produits pendant l'oral.
- Ne pas changer le code source v1.2.1 pendant la préparation ou la démonstration officielle ; toute expérimentation demandée par le professeur se fait dans une copie éphémère non versionnée.
