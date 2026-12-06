# 13 — Répartition de la soutenance

## 1. Règles officielles (relues dans le CDC)

| Source | Règle |
|---|---|
| CDC §14 | « Durée indicative par groupe : 20 minutes (**4 min** architecture, **8 min** démonstration, **6 min** questions individuelles et changement en direct, **2 min** bilan). **Chaque membre intervient.** » |
| CDC §10 | « Soutenance : **6 diapositives maximum**, démonstration exécutable et prise de parole de chaque membre. » |
| CDC §11 | démonstration sur données inconnues ; R1 dans/hors fenêtre ; R2 + contre-exemple ; fichier vide et lignes malformées ; seuil changé dans le JSON ; redémarrage avec incidents retrouvés ; exécuter les tests et **expliquer au moins un test en détail** |
| CDC §12 | chaque étudiant explique une partie **choisie par l'enseignant** ; modification courte en direct possible (ajouter une règle, changer un format d'export, corriger un test) |
| CDC §13 | 3 points sur 20 : « Soutenance, maîtrise individuelle et modification en direct » ; une partie de la note peut être individualisée |
| Support S3 §6 | chaque membre sait lancer le projet, expliquer une fonction et montrer un test |

## 2. Répartition équilibrée proposée (20 min)

Principe : chacun parle **environ 5 minutes**, et chacun présente **son** domaine du CDC §8
(A inventaire/CLI, B supervision, C journaux/détection, D incidents/rapports).

| Temps | Partie | A | B | C | D |
|---|---|---|---|---|---|
| 0:00-1:00 | Diapo 1 : contexte, objectifs, contraintes | **1 min** | | | |
| 1:00-4:00 | Diapo 2 : architecture (schéma) puis chacun son module en 45 s | 45 s (main, commandes, inventory, config) | 45 s (supervision) | 45 s (logs) | 45 s (incidents, rapports) |
| 4:00-12:00 | Démonstration CLI sur données inédites (fiche 12), diapos 3-5 en appui | 2 min inventaire | 2 min supervision | 2 min analyse + seuil | 2 min incidents + redémarrage + rapports |
| 12:00-18:00 | Questions individuelles et modification en direct | ~1 min 30 | ~1 min 30 | ~1 min 30 | ~1 min 30 |
| 18:00-20:00 | Diapo 6 : bilan | 30 s : ce qui est livré | 30 s : limites (simulation, une instance) | 30 s : anomalie corrigée + test | 30 s : IA déclarée, ce que chacun a appris |

Total par membre ≈ 4 min 45 à 5 min 15 (hors questions supplémentaires du jury).
L'interface web n'est montrée **qu'en option** (1 min, fiche 12 §5), après la CLI, si le jury le souhaite.

## 3. Vérification du PowerPoint (`docs/soutenance/ASSR-Sentinel-Soutenance.pptx`)

| Contrôle | Constat (05/12/2026) | Action |
|---|---|---|
| Nombre de diapositives | **6** | conforme (CDC §10) |
| Chiffres | 223 tests (dont 43 web, 180 sans Flask), Crash Test 10/10, qualification 28/28, livraison 32/32, CI 6/6 (12/12 push+PR), 9/9 sur données inédites, 57 %, 41 lignes / 34 événements / 5 non reconnues | conformes aux exécutions réelles |
| Noms | « Membre A … D — **Prénom NOM** » (diapo 1) | **à remplacer par les étudiants** |
| Diapo 3 (notes) | v1.2.0 : « Membre B — 2 min. Inventaire : … » (écart avec le CDC §8) | **corrigé en v1.2.1** : « Membre A puis Membre B — 2 min (1 min chacun) » : A présente F1 inventaire, B présente F2 supervision |
| Temps dans les notes | A 1 min (D1), Tous 3 min / 45 s chacun (D2), diapos 3-5 en appui de la démo (2 min chacun), 6 min questions (~1 min 30 chacun), Tous 2 min / 30 s chacun (D6) | **corrigé en v1.2.1** : total **20 min** conforme au tableau §2 |
| Web | présenté comme « extension facultative » (diapos 2 et 6) | conforme (CDC §3, §15) |
| Limites | « supervision simulée · déduplication imparfaite · une instance en écriture » | conforme au README |

En v1.2.1, `docs/soutenance.md` et le PowerPoint sont alignés : 223 tests (dont 43 web), diapositive 3 partagée A / B,
6 diapositives. Les noms « Prénom NOM » restent **à remplacer par les étudiants**.

## 4. Démonstration obligatoire puis extension

1. **CLI d'abord**, sur `donnees_inedites/` (fiche 12) : c'est elle qui est évaluée (CDC §3).
2. Web ensuite, seulement si le temps le permet, présenté comme extension facultative.
3. **Hors ligne** : tout le scénario CLI fonctionne sans réseau. Si White Devils ou Tailscale est indisponible, aucune
   partie obligatoire n'est perdue ; le web se lance en local (`python wsgi.py`, `127.0.0.1:8080`) ou se montre par
   les captures `docs/captures/web-v12/`.

## 5. Préparer les questions individuelles

| Membre | Fiche | Partie probablement choisie par l'enseignant | Modification en direct probable |
|---|---|---|---|
| A | 02 | `_validate` (continue, doublons), `load_config`, `main` (codes de sortie) | filtre par IP ou par environnement (exercices A1, A3) |
| B | 03 | `run_simulation`, `_choose`, `availability_rate` ; **la question TCP** | changer une règle de choix, écrire un test (B2) |
| C | 04 | `detect_r1` (fenêtre inclusive), `detect_r2`, `event_id` | ajouter R3 (E1), corriger un test (E2) |
| D | 05 | `change_status`, `write_json_atomic`, `build_text_summary` | changer un format d'export (D3), enrichir le résumé (D2) |

Chacun doit **aussi** pouvoir expliquer un module qui n'est pas le sien (CDC §12) : faire tourner les fiches entre
membres lors de la répétition (A interroge C, B interroge D, etc.).

## 6. Contributions et transparence IA

### 6.1 Ce que disent les documents du dépôt

- `docs/journal-equipe.md` : toutes les entrées existantes décrivent du travail **généré par Claude (assistant IA)**,
  « aucune relecture humaine » au moment de l'écriture ; une entrée décrit l'implémentation indépendante d'un membre
  (`assr-sentinel.zip`) dont le journal `auth.log` et des cas de test ont été repris dans `donnees_inedites/` — le nom
  du membre n'est pas indiqué.
- `docs/transparence-ia.md` : outils (ChatGPT : conseil et audit ; Claude : implémentation, tests, documentation),
  exemples de prompts, vérifications réalisées.
- Historique Git : les commits sont enregistrés sous l'identité du compte propriétaire du dépôt ; ils ont été produits
  par l'assistant IA sur instruction de l'équipe. **Ne pas** réécrire l'historique pour les attribuer à quelqu'un.

### 6.2 Séparation humain / IA (à compléter honnêtement par l'équipe)

| Contribution | Auteur selon les documents | À confirmer par |
|---|---|---|
| Code `src/`, `main.py`, `web/`, tests, documentation | Claude (assistant IA), sur instructions | l'équipe |
| Instructions de phase, audits, arbitrages | équipe avec ChatGPT | l'équipe |
| Implémentation indépendante (zip), journal `auth.log`, idées de tests | un membre (nom non renseigné) | le membre concerné |
| Relectures, recette, répétitions, soutenance | **à renseigner** | chaque membre |

### 6.3 Ce que chaque étudiant doit encore faire personnellement

1. Écrire son **nom** dans le journal d'équipe et le PowerPoint.
2. Rédiger **sa propre** entrée de journal : ce qu'il a réellement fait (relecture, tests rejoués, données, choix,
   difficultés), l'aide IA reçue, et ce qu'il a vérifié lui-même.
3. Rejouer le Crash Test sur son module et signer la ligne d'historique.
4. Faire les exercices de sa fiche **sans** la correction, puis expliquer un test en détail.
5. Compléter le bilan S3 (noms, une anomalie, une correction, le résultat du nouveau test, un risque restant).
6. Savoir dire, en une phrase, quelle partie du code a été produite avec l'IA et comment il l'a comprise et vérifiée
   (CDC §12 : « l'IA ne constitue pas une preuve de maîtrise »).

## 7. Check-list collective (J-1)

- [ ] Noms complétés (journal, PowerPoint)
- [ ] Deux répétitions chronométrées (≤ 20 min), chacun ≈ 5 min
- [ ] Démonstration CLI rejouée sur un PC sans réseau
- [ ] `.venv` installé si l'on veut montrer le web en local
- [ ] Chacun a lancé et expliqué son test (fiche 12 §2 étape 5)
- [ ] Chacun sait présenter ANO-AUDIT-001/002/003 (corrigées en v1.2.1) : symptôme, cause, test
- [ ] Journal d'équipe et bilan S3 complétés **par les étudiants**
