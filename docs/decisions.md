# Registre des décisions techniques

Trois sources d'exigences sont distinguées dans toute la documentation :

| Code | Source | Nature |
|---|---|---|
| **CDC** | Cahier des charges *ASSR Sentinel* v1.0 | exigences officielles, notées |
| **S3** | Support pédagogique *Séance 3 — Professionnaliser une application Python* | méthodes et activités (modules, tests, débogage, Crash Test, soutenance) ; ne modifie pas les exigences du CDC |
| **INT** | Décisions internes de l'équipe | choix techniques là où le CDC laisse une liberté |

Les documents pédagogiques originaux ne sont **pas** publiés dans le dépôt (exclus par `.gitignore`).

État : **Validée** = arbitrage rendu (audit P0 du 30/11/2026, à confirmer par l'équipe) · **Ouverte** = à trancher.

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
| INT-10 | Version **1.0.0.dev0** jusqu'à la qualification de livraison ; source unique `src/__init__.py`, `pyproject.toml` vérifié par test | ne pas annoncer 1.0.0 pour un logiciel non qualifié | — | Validée |
| INT-11 | Interface par **commandes** en complément du menu : `inventory`, `supervision`, `analyze`, `incidents`, `report` ; `--environment` pour `inventory` | permettre un code de sortie non nul (CDC §6) et l'automatisation | CDC §5, §6 | Validée |
| INT-12 | Codes de sortie : 0 succès, 1 erreur bloquante, 2 arguments invalides, **3 fonctionnalité non implémentée**, 130 Ctrl+C | le code 3 évite qu'une commande non implémentée passe pour une réussite ou pour une panne | CDC §6 | Validée (code 3 ajouté par Claude, à confirmer) |
| INT-13 | Rapports exemples versionnés dans `docs/exemples/` ; `out/` reste ignoré par Git | `out/` contient des données locales | CDC §10 | Validée |
| INT-14 | Identifiant d'événement = empreinte de la ligne normalisée + rang d'occurrence dans son fichier (voir `contracts.md` §8.4) | réanalyse et fichiers renommés sans doublon, occurrences légitimes conservées | CDC F3 | Validée (limites documentées) |
| INT-15 | Alerte considérée comme déjà connue si même `alert_id` **ou** même règle + même IP (+ compte pour R2) partageant au moins un événement avec une alerte existante | robustesse à l'ajout d'événements antérieurs et au changement de seuil | CDC F3 | Validée |
| INT-16 | Les alertes et incidents déjà enregistrés ne sont jamais supprimés lors d'un changement de seuil | conservation de l'historique | CDC F5 | Validée |
| INT-17 | Persistance : écriture atomique, une seule instance écrivante supportée | simplicité du socle ; limite documentée | CDC F5 | Validée |
| INT-18 | Couche de présentation `src/affichage.py` (texte, tableaux, couleurs ANSI facultatives, désactivées si sortie redirigée ou `NO_COLOR`) | direction visuelle sans dépendance externe | — | Validée |
| INT-19 | Sortie console forcée en UTF-8 (`configure_output_encoding`) | correction de l'anomalie ANO-P0-001 | S3 §5 | Validée |
| INT-20 | Nombre maximal de lignes d'anomalies affichées en console (le détail complet allant dans les rapports) | lisibilité | CDC F1 | **Ouverte** (Phase 1) |
| INT-21 | Messages SSH supplémentaires (`Invalid user …`, `Connection closed by authenticating user …`) | non exigés par le CDC | CDC F3 | **Ouverte** (Phase 2) |
