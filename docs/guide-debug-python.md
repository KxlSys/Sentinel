# Guide de débogage Python (VS Code)

Objectif (support S3 §4) : savoir **lire une erreur**, **observer** le programme pendant son exécution
et **reproduire** une anomalie avant de la corriger.

Prérequis : VS Code avec les extensions **Python** et **Python Debugger** (Microsoft).
Ouvrir le **dossier** du projet (*Fichier > Ouvrir le dossier*), pas un fichier isolé.

## 1. Lire un traceback

Un traceback est la trace de la chaîne d'appels au moment de l'erreur. **Lire la dernière ligne en premier** :
elle donne le type d'erreur et le message. Remonter ensuite vers le haut pour trouver la ligne **de notre
code** (dans `src/` ou `main.py`) qui a déclenché l'erreur.

```text
Traceback (most recent call last):
  File "main.py", line 12, in <module>          <- point de départ
    print(moyenne([]))
  File "main.py", line 5, in moyenne            <- ligne fautive
    return total / len(valeurs)
ZeroDivisionError: division by zero             <- LIRE ICI D'ABORD
```

| Erreur fréquente | Cause probable |
|---|---|
| `KeyError: 'gravite'` | clé absente d'un dictionnaire → utiliser `.get()` ou valider l'entrée |
| `TypeError: unsupported operand type(s) for +=: 'int' and 'str'` | une valeur lue d'un fichier est une chaîne, pas un nombre |
| `ZeroDivisionError` | liste vide → cas limite à traiter explicitement |
| `FileNotFoundError` | chemin relatif interprété depuis un autre dossier que prévu |
| `json.JSONDecodeError` | fichier JSON mal formé (virgule en trop, guillemets) |
| `ModuleNotFoundError: No module named 'src'` | programme lancé depuis le mauvais dossier |

Dans Sentinel, les erreurs **prévues** sont transformées en messages clairs (`SentinelError`) :
un traceback visible par l'utilisateur signale donc une anomalie à consigner dans
[`journal-anomalies.md`](journal-anomalies.md).

## 2. Points d'arrêt et commandes

Un **point d'arrêt** suspend le programme **avant** l'exécution de la ligne. On le place en cliquant
à gauche du numéro de ligne (pastille rouge).

| Touche | Action |
|---|---|
| **F5** | démarrer le débogage, ou **reprendre** jusqu'au prochain point d'arrêt |
| **F10** | exécuter la ligne courante **sans entrer** dans les fonctions appelées (*Step Over*) |
| **F11** | **entrer** dans la fonction appelée sur la ligne courante (*Step Into*) |
| Shift+F11 | terminer la fonction courante et revenir à l'appelant (*Step Out*) |
| **Shift+F5** | **arrêter** le débogage |

Le panneau **Variables** affiche les valeurs locales ; le panneau **Espion** (*Watch*) permet de suivre
une expression (ex. `len(evenements)`) ; la **Console de débogage** permet d'évaluer du code au point d'arrêt.

## 3. Configurations fournies (`.vscode/launch.json`)

Dans l'onglet *Exécuter et déboguer* (Ctrl+Shift+D), choisir :

| Configuration | Usage |
|---|---|
| Sentinel : menu interactif | lance `main.py` ; saisir les choix dans le terminal intégré |
| Sentinel : commande inventory | lance `main.py inventory` |
| Sentinel : tous les tests | lance `python -m unittest discover -s tests -v` sous le débogueur |
| Fichier Python courant | lance le fichier ouvert (pratique pour les exercices `demo_assr`) |

Ces configurations n'utilisent que `${workspaceFolder}` et `${file}` : aucun chemin personnel.

## 4. Méthode pour une anomalie

1. **Reproduire** : noter la commande, la configuration et le fichier d'entrée exacts. Réduire l'entrée au minimum qui provoque encore l'erreur.
2. **Écrire un test qui échoue** avec cette entrée (`unittest`). Le lancer : il doit être rouge.
3. **Observer** : placer un point d'arrêt juste avant la ligne suspecte, F5, puis F10/F11 en surveillant les variables.
4. **Corriger** la cause, pas le symptôme.
5. **Rejouer** le test (vert) **et** toute la suite (`python -m unittest discover -s tests -v`) pour vérifier qu'il n'y a pas de régression.
6. **Consigner** l'anomalie dans `journal-anomalies.md` (modèle fourni).

Exemple réel du projet : ANO-P0-001 (encodage de la sortie sous Windows).

## 5. Exemple pas à pas dans Sentinel

1. Ouvrir `src/config.py`, placer un point d'arrêt sur la première ligne de `_require_int`.
2. Lancer la configuration *Sentinel : tous les tests* (F5).
3. À l'arrêt, observer `value` et `key` dans **Variables** ; F10 plusieurs fois.
4. Essayer avec le test `test_threshold_boolean_rejected` : `value` vaut `True`. Constater pourquoi la
   condition `isinstance(value, bool)` est vérifiée **avant** `isinstance(value, int)` (en Python, `True` est un `int`).
5. Shift+F5 pour arrêter.

## 6. Pièges fréquents

- Lancer depuis le mauvais dossier : toujours lancer `python main.py` et les tests **depuis la racine** du dépôt.
- Fichier non enregistré : VS Code exécute la version **sur le disque**.
- Ne pas laisser de `print()` de débogage dans `src/` (un test le refuse) : utiliser le débogueur.
- `assert` ne doit pas servir à valider des saisies en production (désactivable avec `python -O`) ; il est réservé aux tests.
