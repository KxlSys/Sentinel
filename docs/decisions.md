# Registre des décisions techniques

Trois sources d'exigences sont distinguées dans toute la documentation :

| Code | Source | Nature |
|---|---|---|
| **CDC** | Cahier des charges *ASSR Sentinel* v1.0 | exigences officielles, notées |
| **S3** | Support pédagogique *Séance 3 — Professionnaliser une application Python* | méthodes et activités (modules, tests, débogage, Crash Test, soutenance) ; ne modifie pas les exigences du CDC |
| **INT** | Décisions internes de l'équipe | choix techniques là où le CDC laisse une liberté |

Les documents pédagogiques originaux ne sont **pas** publiés dans le dépôt (exclus par `.gitignore`).

État : **Validée** = arbitrage rendu (audit P0 du 30/11/2026, à confirmer par l'équipe) · **Définitive** = arbitrage final P0-GATE · **Ouverte** = à trancher.

| ID | Décision | Justification | Source liée | État |
|---|---|---|---|---|
| INT-01 | Fenêtre temporelle **inclusive** : deux événements séparés d'exactement M minutes sont dans la même fenêtre | lecture naturelle de « N échecs en M minutes » ; testée par les cas limites T18a/T18b | CDC F3, §11 | Validée |
| INT-02 | Chemins relatifs résolus depuis le **dossier du fichier de configuration** | résultat indépendant du répertoire courant | CDC F6 | Validée |
| INT-03 | Supervision : pour un même (machine, port), le résultat valide **le plus récent** est retenu | un scénario peut contenir un historique | CDC F2 | Validée |
| INT-04 | Supervision : à horodatage identique et statuts contradictoires, le statut **le plus défavorable** est retenu (ERROR > DOWN > UP) + anomalie `CONFLICTING_RESULTS` | stratégie déterministe et prudente : ne jamais masquer une panne | CDC F2 | Validée |
| INT-05 | Supervision : service sans résultat dans le scénario → **ERROR** + anomalie `MISSING_SCENARIO` | absence d'information = pas de preuve de disponibilité | CDC F2 | Validée |
| INT-06 | Inventaire : identifiant dupliqué → la **première occurrence valide** est conservée, les autres signalées (`DUPLICATE_ID`) | une occurrence invalide ne doit pas « bloquer » l'identifiant | CDC F1 | Validée |
| INT-07 | Inventaire : machine dont un champ essentiel est invalide (id, nom, IP, environnement, liste de services) → **machine rejetée** | données de la machine inexploitables | CDC F1 | Validée |
| INT-08 | Inventaire : service invalide → **seul ce service** est rejeté si la machine garde au moins un service valide ; machine **sans aucun service valide → rejetée** (y compris liste vide) | conserver le maximum de données exploitables ; une machine sans service n'a rien à superviser | CDC F1 | Validée |
| INT-09 | Configuration : clés supplémentaires `logs.default_year`, `logs.default_timezone`, `detection.rX.severity` ; fuseaux limités à `UTC` et décalages fixes | journaux syslog sans année ; `zoneinfo` exige `tzdata` sous Windows | CDC F1, F3 | Validée |
| INT-10 | Version **1.0.0.dev0** jusqu'à la qualification de livraison ; source unique `src/__init__.py`, `pyproject.toml` vérifié par test | ne pas annoncer 1.0.0 pour un logiciel non qualifié | — | **Appliquée** : 1.0.0 publiée le 30/11/2026 après qualification |
| INT-11 | Interface par **commandes** en complément du menu : `inventory`, `supervision`, `analyze`, `incidents`, `report` ; `--environment` pour `inventory` | permettre un code de sortie non nul (CDC §6) et l'automatisation | CDC §5, §6 | Validée |
| INT-12 | Codes de sortie : 0 succès, 1 erreur métier bloquante (ou fichier), 2 arguments invalides, **3 fonctionnalité non implémentée**, 130 interruption. À la livraison, toutes les commandes obligatoires doivent être opérationnelles (plus aucun code 3) | le code 3 évite qu'une commande non implémentée passe pour une réussite ou pour une panne | CDC §6 | **Définitive** (P0-GATE) |
| INT-13 | Rapports exemples versionnés dans `docs/exemples/` ; `out/` reste ignoré par Git | `out/` contient des données locales | CDC §10 | Validée |
| INT-14 | Identifiant d'événement = empreinte de la ligne normalisée + rang d'occurrence dans son fichier (voir `contracts.md` §8.4) | réanalyse et fichiers renommés sans doublon, occurrences légitimes conservées | CDC F3 | Validée (limites documentées) |
| INT-15 | Rapprochement des alertes par **clé d'identité propre à la règle** : R1 = (IP) ancrée sur le premier échec, rapprochée aussi par événement commun ; R2 = (IP, **compte**, **succès**) ancrée sur le succès, sans rapprochement par recouvrement. Deux alertes R2 de comptes différents ne sont jamais fusionnées (`contracts.md` §8.5) | robustesse à l'ajout d'événements antérieurs et au changement de seuil, sans absorber des alertes distinctes | CDC F3 | **Définitive** (révisée en P0-GATE) |
| INT-16 | Les alertes et incidents déjà enregistrés ne sont jamais supprimés lors d'un changement de seuil | conservation de l'historique | CDC F5 | Validée |
| INT-17 | Persistance : écriture atomique, une seule instance écrivante supportée | simplicité du socle ; limite documentée | CDC F5 | Validée |
| INT-18 | Couche de présentation `src/affichage.py` (texte, tableaux, couleurs ANSI facultatives, désactivées si sortie redirigée ou `NO_COLOR`) | direction visuelle sans dépendance externe | — | Validée |
| INT-19 | Sortie console forcée en UTF-8 (`configure_output_encoding`) | correction de l'anomalie ANO-P0-001 | S3 §5 | Validée |
| INT-20 | Console : au plus **20** anomalies détaillées par défaut, configurable (`display.max_anomalies`, 0 à 10 000, section facultative) ; toujours afficher total, affichées et non affichées (`affichage.format_anomalies`). Présentation seulement : toutes les anomalies restent exportables | lisibilité sans perte d'information | CDC F1 | **Définitive** (P0-GATE, implémentée) |
| INT-21 | Journaux SSH : horodatages syslog (y compris jour sur un chiffre) et ISO 8601 ; messages M1 `Accepted`, M2 `Failed`, M3 `Failed … invalid user`, M4 `User … not allowed` (refus), M5 `Invalid user` reconnu mais non compté comme échec (évite le double comptage) ; IPv4 et IPv6 ; limites documentées (`formats-donnees.md` §5) | couverture des journaux OpenSSH classiques sans fausser R1 | CDC F3 | **Définitive** (P0-GATE ; moteur non implémenté) |
| INT-22 | Intégration parallèle : une **zone par lot** dans `main.py` (traitement + enregistrement `HANDLERS` + imports du lot) ; `models.py`, `config.py`, `affichage.py`, `exceptions.py` et le reste de `main.py` modifiés seulement via le responsable de l'intégration (Membre A) ; chaque lot a ses propres fichiers de tests | éviter les conflits de fusion entre 4 branches | CDC §8 | **Remplacée** : l'implémentation a été faite d'un seul tenant (`feature/core`) ; les traitements sont dans `src/commandes.py`, une section par fonctionnalité |
| INT-23 | Tous les fichiers d'entrée sont lus en `utf-8-sig` (BOM accepté) | fichiers modifiés avec le Bloc-notes ou PowerShell 5 (ANO-P0-002) | CDC §11 | **Définitive** (P0-GATE) |
