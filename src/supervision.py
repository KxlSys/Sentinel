"""F2 — Supervision simulée des services.

Responsable : Membre B — branche ``feature/supervision`` — Phase 2.
ÉTAT : NON IMPLÉMENTÉ. Seuls les contrats (signatures) sont figés ici.

Règles à respecter (cahier des charges F2, §6) :
- mode simulation obligatoire, SANS RÉSEAU : les statuts UP/DOWN/ERROR sont
  lus dans le fichier de scénarios JSON (remplaçable sans changer le code) ;
- aucun contrôle TCP réel dans le socle (extension facultative ultérieure,
  uniquement sur cibles de laboratoire autorisées) ;
- un service DOWN/ERROR n'interrompt pas le traitement des autres ;
- bilan par machine et bilan global ; aucune division par zéro.

Dépendances autorisées : models, exceptions.
"""

from __future__ import annotations

from pathlib import Path

from .models import Machine, SupervisionReport, SupervisionResult


def load_scenarios(path: Path) -> list[SupervisionResult]:
    """Lit le fichier de scénarios JSON.

    Sortie  : liste de ``SupervisionResult`` (une entrée par contrôle simulé).
    Erreurs : ``ScenarioError`` (fichier introuvable, JSON invalide, racine
              incorrecte). Une entrée invalide isolée doit être signalée
              comme anomalie par ``run_simulation``, pas faire échouer le tout.
    """
    raise NotImplementedError("supervision.load_scenarios — prévu en Phase 2 (Membre B)")


def run_simulation(machines: list[Machine], scenarios: list[SupervisionResult]) -> SupervisionReport:
    """Associe chaque service de l'inventaire à son résultat simulé.

    Règles proposées (à valider, voir docs/contracts.md) :
    - plusieurs résultats pour un même (machine, port) : le plus récent gagne ;
    - service sans résultat dans le scénario : statut ERROR + anomalie ;
    - résultat visant une machine/un port absent de l'inventaire : anomalie.
    """
    raise NotImplementedError("supervision.run_simulation — prévu en Phase 2 (Membre B)")
