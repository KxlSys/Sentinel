# Guide de travail autonome — dossier `demo_assr`

Le support pédagogique S3 demande de réaliser ses démonstrations et exercices **dans un dossier
séparé de Sentinel**, puis d'appliquer les méthodes au projet. Ce guide organise ce travail ;
il ne reprend pas le contenu du support (à consulter dans sa version d'origine) et ne fournit
**aucune solution**.

> Les activités ci-dessous sont **à réaliser par chaque étudiant**. Ce dépôt ne contient aucun
> exercice réalisé et ne prétend pas qu'ils l'ont été.

## 1. Où travailler

```text
Documents/
├── demo_assr/          <- exercices S3 (hors dépôt Sentinel)
└── assr-sentinel/      <- le projet (dépôt Git)
```

Ne **pas** créer `demo_assr/` dans le dépôt Sentinel (il est de toute façon ignoré par `.gitignore`).
Aucun fichier de `demo_assr/` ne doit être importé par le code de Sentinel.

## 2. Parcours conseillé

| Étape | Activité S3 | Lien avec Sentinel | Preuve à conserver |
|---|---|---|---|
| 1 | Modules, imports, bloc `if __name__ == "__main__":` | `src/` découpé en modules ; `main.py` protégé par ce bloc (test `test_main_runs_only_under_name_guard`) | vos scripts + sortie console |
| 2 | Pourquoi une fonction de détection ne contient pas `input()` | règle vérifiée par `test_business_modules_never_print_nor_ask_input` | explication écrite (3 lignes) |
| 3 | Noms de fichiers à éviter (`json.py`, `socket.py`…) | test `test_no_module_shadows_the_standard_library` | — |
| 4 | Test de port TCP sur **localhost uniquement** | supervision **simulée** dans Sentinel ; contrôle TCP réel = extension facultative | sortie `True` / `False` |
| 5 | `assert` puis `unittest` : cas nominal, limite, erreur | `tests/` ; cas limites T16-T21 | sortie `python -m unittest -v` |
| 6 | Expérience `>=` remplacé par `>` | même expérience sur le futur test du seuil exact (T16a) | ligne en échec + explication |
| 7 | Débogueur VS Code (F5, F10, F11, Shift+F5) | [`guide-debug-python.md`](guide-debug-python.md) | capture ou description des valeurs observées |
| 8 | Robustesse d'une fonction face à des entrées invalides | règle « donnée invalide = anomalie, pas plantage » | tests écrits |
| 9 | Sentinel Crash Test | [`sentinel-crash-test.md`](sentinel-crash-test.md) | fiche complétée |
| 10 | Préparation de la soutenance | [`preparation-soutenance.md`](preparation-soutenance.md) | réponses aux 10 questions |

## 3. Règles de sécurité

- Contrôles TCP **uniquement** sur `127.0.0.1` ou des machines explicitement autorisées.
- Le petit serveur local de démonstration doit être lancé dans un dossier **sans fichiers sensibles** et arrêté après l'exercice (Ctrl+C).
- Aucune donnée réelle : utiliser des IP de documentation (`192.0.2.x`, `198.51.100.x`, `203.0.113.x`).

## 4. Appliquer à Sentinel (obligatoire, S3)

Chaque étudiant :
1. choisit **une fonction** de son module Sentinel et décrit **trois entrées** avec le résultat attendu (nominal, limite, erreur) ;
2. écrit les tests correspondants dans `tests/` ;
3. note dans [`journal-equipe.md`](journal-equipe.md) ce qu'il a réalisé et ce qu'il a vérifié lui-même.
