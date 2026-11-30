# Rapports exemples

Livrable du cahier des charges (§10) : rapports CSV, JSON et TXT **générés par le logiciel**, sans retouche.

| Fichier | Contenu |
|---|---|
| `supervision.csv` | un service contrôlé par ligne (7 services) |
| `alertes-incidents.json` | 4 alertes, 2 incidents (1 OPEN, 1 IN_PROGRESS) et leur historique |
| `resume.txt` | services indisponibles, IP suspectes, incidents non résolus, 13 anomalies |

Procédure suivie (30/11/2026, branche `feature/core`, Windows 11, Python 3.13.14), sur une copie des
données de démonstration :

```bash
python main.py --config <copie>/config.json analyze
python main.py --config <copie>/config.json incidents --convert 4
python main.py --config <copie>/config.json incidents --convert 1
python main.py --config <copie>/config.json incidents --status 2 IN_PROGRESS --comment "blocage de l'IP demandé"
python main.py --config <copie>/config.json report
```

Les fichiers de `<copie>/out/` ont ensuite été copiés ici sans modification.
Les dates des incidents sont celles de l'exécution.
