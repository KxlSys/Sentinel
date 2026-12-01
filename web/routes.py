"""Pages (GET, lecture seule) et actions (POST protégées) de l'interface web.

Chaque action :
- s'exécute sous le verrou des écritures (``@exclusif``) ;
- appelle le moteur via ``services`` ;
- inscrit son résultat réel dans l'historique (succès ou échec) ;
- répond par une redirection + message, ou en JSON si elle est appelée par le JavaScript de la page
  (en-tête ``X-Requested-With: fetch``), ce qui permet d'actualiser les indicateurs sans recharger.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone

from flask import abort, current_app, flash, jsonify, redirect, render_template, request, send_from_directory, url_for

from src import incidents as inc
from src.exceptions import ConfigError, SentinelError
from src.inventory import filter_by_environment
from src.models import ALLOWED_TRANSITIONS, Environment, IncidentStatus, Severity, SshEventType

from . import historique, imports, jeux, services
from .stockage import exclusif

REPORT_FILES = ("supervision.csv", "alertes-incidents.json", "resume.txt")
ALERT_ID = re.compile(r"^R[12]-[0-9a-f]{16}$")
INCIDENT_ID = re.compile(r"^INC-\d{4}$")
IMPORT_ID = re.compile(r"^[0-9a-f]{12}$")
MAX_COMMENT = 200
MAX_EVENEMENTS = 200


def enregistrer_routes(app):  # noqa: C901 — une fonction par page, regroupées ici pour la lisibilité

    def jeu():
        return app.extensions["sentinel_jeu"]()

    def racine():
        return jeux.web_root(app.config["SENTINEL_CONFIG"])

    def journaliser(action, resultat, succes=True):
        historique.ajouter(racine(), action, jeu().libelle, resultat, succes)

    def repondre(message, categorie, cible):
        """Réponse d'une action : JSON pour le JavaScript, sinon message + redirection."""
        if request.headers.get("X-Requested-With") == "fetch":
            return jsonify(ok=categorie == "success", message=message, categorie=categorie), (200 if categorie == "success" else 400)
        flash(message, categorie)
        return redirect(cible)

    def action(nom, fonction, cible):
        """Exécute une action métier ; une erreur prévue devient un message clair (et une ligne d'historique)."""
        try:
            message = fonction()
        except SentinelError as exc:
            journaliser(nom, str(exc), succes=False)
            return repondre(f"{nom} impossible : {exc}", "error", cible)
        journaliser(nom, message)
        return repondre(message, "success", cible)

    # ======================= Tableau de bord =======================

    @app.get("/")
    def dashboard():
        j = jeu()
        ind = services.indicateurs(j)
        sup, ana = ind["supervision"], ind["analyse"]
        return render_template(
            "dashboard.html", active="dashboard", ind=ind, sup=sup, ana=ana,
            donut=services.status_donut(sup["up"], sup["down"], sup["error"]) if sup else None,
            down=services.down_services(sup["resultats"]) if sup else [],
            top=services.bars(ana["top_ip"][:5], "red") if ana else [],
            incidents_bars=services.bars([(k, v) for k, v in ind["incident_counts"].items()], "cyan"),
            colonnes_alertes=services.colonnes(services.executions_analyse(j), [("detectees", "alerte")]),
            operations=historique.lister(racine())[:6],
            open_incidents=[i for i in ind["incidents"] if i.status is not IncidentStatus.RESOLVED][:4])

    @app.post("/actions/tout")
    @exclusif
    def tout_actualiser():
        def faire():
            j = jeu()
            sup = services.lancer_supervision(j)
            ana = services.lancer_analyse(j)
            detectees, ajoutees, total = services.enregistrer_alertes(j)
            return (f"Résultats actualisés : {sup['total']} service(s) contrôlé(s) ({sup['up']} UP, {sup['down']} DOWN, "
                    f"{sup['error']} ERROR) ; {ana['evenements']} événement(s) SSH, {detectees} alerte(s) détectée(s), "
                    f"{ajoutees} nouvelle(s).")
        return action("Actualisation complète", faire, url_for("dashboard"))

    # ======================= Jeux et sources de données =======================

    @app.post("/jeu")
    @exclusif
    def choisir_jeu():
        categorie = request.form.get("jeu", "")
        if categorie not in jeux.LIBELLES:
            abort(400, "Jeu de données inconnu.")
        try:
            choisi = jeux.choisir(app.config["SENTINEL_CONFIG"], categorie)
        except SentinelError as exc:
            historique.ajouter(racine(), "Changement de jeu de données", jeux.LIBELLES[categorie], str(exc), False)
            return repondre(f"Changement impossible : {exc}", "error", request.referrer or url_for("dashboard"))
        return repondre(f"Jeu actif : {choisi.libelle}.", "success", url_for("dashboard"))

    @app.get("/sources")
    def sources():
        donnees = imports.registre(racine())
        fichiers = sorted(donnees["fichiers"], key=lambda e: e["importe_le"], reverse=True)
        for entree in fichiers:
            entree["date"] = datetime.fromisoformat(entree["importe_le"])
        return render_template("sources.html", active="sources", fichiers=fichiers, actifs=donnees.get("actifs", {}),
                               types=imports.TYPES, max_octets=imports.MAX_OCTETS, complet=imports.complet(racine()))

    @app.post("/sources/importer")
    @exclusif
    def importer():
        type_fichier = request.form.get("type", "")
        envoi = request.files.get("fichier")
        if envoi is None or not envoi.filename:
            return repondre("Aucun fichier sélectionné.", "error", url_for("sources"))
        contenu = envoi.read(imports.MAX_OCTETS + 1)
        try:
            entree = imports.importer(racine(), type_fichier, envoi.filename, contenu)
        except SentinelError as exc:
            historique.ajouter(racine(), "Importation de fichier", "—", str(exc), False)
            return repondre(f"Importation refusée : {exc}", "error", url_for("sources"))
        libelle = imports.libelle_minuscule(entree["type"])
        if entree["statut"] == "rejeté":
            historique.ajouter(racine(), f"Importation : {libelle}", "—",
                               f"« {entree['nom']} » rejeté : {entree['erreur']}", False)
            return repondre(f"« {entree['nom']} » rejeté par le moteur : {entree['erreur']}", "error",
                            url_for("source", identifiant=entree["id"]))
        historique.ajouter(racine(), f"Importation : {libelle}", "—",
                           f"« {entree['nom']} » validé : {entree['resume']}, {entree['nb_anomalies']} anomalie(s)")
        return repondre(f"« {entree['nom']} » validé : {entree['resume']}, {entree['nb_anomalies']} anomalie(s). "
                        "Vérifiez l'aperçu puis activez-le.", "success", url_for("source", identifiant=entree["id"]))

    @app.get("/sources/<identifiant>")
    def source(identifiant):
        if not IMPORT_ID.match(identifiant):
            abort(404, "Fichier importé inconnu.")
        try:
            entree = imports.entree(racine(), identifiant)
        except SentinelError:
            abort(404, "Fichier importé inconnu.")
        entree = dict(entree, date=datetime.fromisoformat(entree["importe_le"]))
        actif = imports.registre(racine()).get("actifs", {}).get(entree["type"]) == identifiant
        return render_template("source.html", active="sources", entree=entree, apercu=imports.apercu(racine(), entree),
                               libelle=imports.TYPES[entree["type"]]["libelle"],
                               libelle_min=imports.libelle_minuscule(entree["type"]), actif=actif)

    @app.post("/sources/<identifiant>/activer")
    @exclusif
    def activer(identifiant):
        if not IMPORT_ID.match(identifiant):
            abort(404, "Fichier importé inconnu.")
        try:
            entree = imports.activer(racine(), identifiant)
        except SentinelError as exc:
            historique.ajouter(racine(), "Activation d'un fichier importé", "—", str(exc), False)
            return repondre(f"Activation impossible : {exc}", "error", url_for("source", identifiant=identifiant))
        libelle = imports.libelle_minuscule(entree["type"])
        suite = ("Le jeu « Données importées » est complet : sélectionnez-le dans l'en-tête."
                 if imports.complet(racine()) else "Activez aussi les autres types pour compléter le jeu importé.")
        historique.ajouter(racine(), f"Activation : {libelle}", jeux.LIBELLES[jeux.IMPORT], f"« {entree['nom']} » actif")
        return repondre(f"« {entree['nom']} » activé ({libelle}). {suite}", "success", url_for("sources"))

    # ======================= Inventaire et supervision =======================

    @app.get("/inventaire")
    def inventaire():
        cfg = jeu().config
        wanted = request.args.get("environnement", "")
        if wanted and wanted not in [e.value for e in Environment]:
            abort(400, f"Environnement inconnu : « {wanted} » (production ou test).")
        result = services.load_inventory(cfg)
        machines = filter_by_environment(result.machines, Environment(wanted)) if wanted else result.machines
        return render_template("inventaire.html", active="inventaire", result=result, machines=machines,
                               wanted=wanted, source=cfg.inventory_path.name)

    @app.get("/supervision")
    def supervision():
        j = jeu()
        sup = services.derniere_supervision(j)
        statut = request.args.get("statut", "")
        machine = request.args.get("machine", "")
        if statut and statut not in ("UP", "DOWN", "ERROR"):
            abort(400, f"Statut inconnu : « {statut} ».")
        resultats = sup["resultats"] if sup else []
        machines = sorted({r["machine"] for r in resultats})
        if machine and machine not in machines:
            abort(400, f"Machine inconnue : « {machine} ».")
        filtres = [r for r in resultats if (not statut or r["statut"] == statut) and (not machine or r["machine"] == machine)]
        return render_template("supervision.html", active="supervision", sup=sup, resultats=filtres, statut=statut,
                               machine=machine, machines=machines,
                               donut=services.status_donut(sup["up"], sup["down"], sup["error"]) if sup else None,
                               colonnes=services.colonnes(services.executions_supervision(j),
                                                          [("up", "up"), ("down", "down"), ("error", "error")]),
                               scenario=j.config.scenario_path.name)

    @app.post("/supervision/lancer")
    @exclusif
    def lancer_supervision():
        def faire():
            sup = services.lancer_supervision(jeu())
            dispo = f"{sup['disponibilite'] * 100:.0f} %" if sup["disponibilite"] is not None else "n/a"
            return (f"Supervision terminée : {sup['total']} service(s) contrôlé(s) — {sup['up']} UP, {sup['down']} DOWN, "
                    f"{sup['error']} ERROR, disponibilité {dispo}.")
        return action("Supervision", faire, url_for("supervision"))

    # ======================= Analyse SSH =======================

    @app.get("/analyse")
    def analyse():
        j = jeu()
        ana = services.derniere_analyse(j)
        ip, compte, resultat = (request.args.get(k, "").strip() for k in ("ip", "compte", "resultat"))
        if resultat and resultat not in ("SUCCESS", "FAILURE"):
            abort(400, f"Résultat inconnu : « {resultat} ».")
        log_result = services.parse_logs(j.config)
        evenements = [e for e in log_result.events
                      if (not ip or e.ip == ip) and (not compte or e.user == compte)
                      and (not resultat or e.event_type is SshEventType(resultat))]
        return render_template("analyse.html", active="analyse", ana=ana, log=log_result, cfg=j.config,
                               evenements=evenements[:MAX_EVENEMENTS], nb_evenements=len(evenements),
                               filtres={"ip": ip, "compte": compte, "resultat": resultat},
                               detectees=[inc.alert_from_dict(a) for a in ana["alertes"]] if ana else [],
                               top=services.bars(ana["top_ip"], "red") if ana else [],
                               comptes=services.bars(ana["echecs_par_compte"], "cyan") if ana else [],
                               fichiers=[p.name for p in j.config.log_paths])

    @app.post("/analyse/lancer")
    @exclusif
    def lancer_analyse():
        def faire():
            ana = services.lancer_analyse(jeu())
            nouvelles = ana["detectees"] - ana["deja_enregistrees"]
            return (f"Analyse SSH : {ana['lignes']} ligne(s), {ana['evenements']} événement(s), {ana['detectees']} alerte(s) "
                    f"détectée(s) dont {nouvelles} non encore enregistrée(s).")
        return action("Analyse SSH", faire, url_for("analyse"))

    @app.post("/analyse/enregistrer")
    @exclusif
    def enregistrer_alertes():
        def faire():
            detectees, ajoutees, total = services.enregistrer_alertes(jeu())
            return f"Alertes enregistrées : {detectees} détectée(s), {ajoutees} nouvelle(s), {total} au total."
        return action("Enregistrement des alertes", faire, url_for("alertes"))

    @app.post("/actions/analyser")
    @exclusif
    def analyser_et_enregistrer():
        def faire():
            j = jeu()
            ana = services.lancer_analyse(j)
            detectees, ajoutees, total = services.enregistrer_alertes(j)
            return (f"Analyse SSH : {ana['evenements']} événement(s), {detectees} alerte(s) détectée(s), "
                    f"{ajoutees} nouvelle(s) enregistrée(s), {total} au total.")
        return action("Analyse SSH et enregistrement", faire, url_for("dashboard"))

    # ======================= Alertes et incidents =======================

    @app.get("/alertes")
    def alertes():
        cfg = jeu().config
        toutes = sorted(inc.load_alerts(cfg.alerts_path), key=lambda a: a.timestamp, reverse=True)
        converties = {i.alert_id: i.incident_id for i in inc.load_incidents(cfg.incidents_path)}
        q, regle, gravite, etat = (request.args.get(k, "").strip() for k in ("q", "regle", "gravite", "etat"))
        if regle and regle not in ("R1", "R2"):
            abort(400, "Règle inconnue.")
        if gravite and gravite not in [s.value for s in Severity]:
            abort(400, "Gravité inconnue.")
        if etat and etat not in ("a-traiter", "converties"):
            abort(400, "Filtre inconnu.")
        liste = [a for a in toutes
                 if (not q or q.lower() in f"{a.ip} {a.user or ''} {a.description}".lower())
                 and (not regle or a.rule == regle) and (not gravite or a.severity.value == gravite)
                 and (not etat or (a.alert_id in converties) == (etat == "converties"))]
        return render_template("alertes.html", active="alertes", alerts=liste, total=len(toutes), converted=converties,
                               filtres={"q": q, "regle": regle, "gravite": gravite, "etat": etat},
                               severities=services.bars(services.severity_counts(toutes), "orange"),
                               gravites=[s.value for s in Severity])

    @app.post("/alertes/<alert_id>/incident")
    @exclusif
    def convertir(alert_id):
        if not ALERT_ID.match(alert_id):
            abort(404, "Identifiant d'alerte invalide.")
        cfg = jeu().config
        alert = next((a for a in inc.load_alerts(cfg.alerts_path) if a.alert_id == alert_id), None)
        if alert is None:
            abort(404, "Alerte inconnue.")
        items = inc.load_incidents(cfg.incidents_path)
        try:
            created = inc.create_incident_from_alert(items, alert, datetime.now(timezone.utc))
        except SentinelError as exc:
            journaliser("Création d'incident", str(exc), succes=False)
            return repondre(str(exc), "error", url_for("alertes"))
        inc.save_incidents(items, cfg.incidents_path)
        journaliser("Création d'incident", f"incident {created.incident_id} créé (OPEN) depuis l'alerte {alert_id}")
        return repondre(f"Incident {created.incident_id} créé (OPEN).", "success",
                        url_for("incident", incident_id=created.incident_id))

    @app.get("/incidents")
    def incidents():
        items = inc.load_incidents(jeu().config.incidents_path)
        wanted, q = request.args.get("statut", ""), request.args.get("q", "").strip()
        if wanted and wanted not in [s.value for s in IncidentStatus]:
            abort(400, f"Statut inconnu : « {wanted} ».")
        shown = [i for i in items if (not wanted or i.status.value == wanted)
                 and (not q or q.lower() in f"{i.incident_id} {i.description}".lower())]
        return render_template("incidents.html", active="incidents", incidents=shown, wanted=wanted, q=q,
                               counts=services.incident_counts(items))

    @app.get("/incidents/<incident_id>")
    def incident(incident_id):
        if not INCIDENT_ID.match(incident_id):
            abort(404, "Identifiant d'incident invalide.")
        item = inc.get_incident(inc.load_incidents(jeu().config.incidents_path), incident_id)
        return render_template("incident.html", active="incidents", incident=item,
                               next_statuses=sorted(ALLOWED_TRANSITIONS[item.status], key=lambda s: s.value))

    @app.post("/incidents/<incident_id>/statut")
    @exclusif
    def changer_statut(incident_id):
        if not INCIDENT_ID.match(incident_id):
            abort(404, "Identifiant d'incident invalide.")
        cfg = jeu().config
        cible = url_for("incident", incident_id=incident_id)
        comment = request.form.get("commentaire", "").strip()
        status_text = request.form.get("statut", "")
        if len(comment) > MAX_COMMENT:
            return repondre(f"Commentaire trop long ({len(comment)} caractères, {MAX_COMMENT} au maximum).", "error", cible)
        if status_text not in [s.value for s in IncidentStatus]:
            return repondre("Statut inconnu.", "error", cible)
        items = inc.load_incidents(cfg.incidents_path)
        try:
            inc.change_status(items, incident_id, IncidentStatus(status_text), datetime.now(timezone.utc), comment)
        except SentinelError as exc:
            journaliser("Changement de statut", str(exc), succes=False)
            return repondre(str(exc), "error", cible)
        inc.save_incidents(items, cfg.incidents_path)
        journaliser("Changement de statut", f"{incident_id} : {status_text}" + (f" « {comment} »" if comment else ""))
        return repondre(f"{incident_id} : statut {status_text} enregistré.", "success", cible)

    # ======================= Rapports, historique, paramètres =======================

    @app.get("/rapports")
    def rapports():
        cfg = jeu().config
        files = [{"name": name, "size": (cfg.reports_dir / name).stat().st_size,
                  "date": datetime.fromtimestamp((cfg.reports_dir / name).stat().st_mtime)}
                 for name in REPORT_FILES if (cfg.reports_dir / name).is_file()]
        summary_path = cfg.reports_dir / "resume.txt"
        summary = summary_path.read_text(encoding="utf-8") if summary_path.is_file() else ""
        return render_template("rapports.html", active="rapports", files=files, summary=summary)

    @app.post("/rapports/generer")
    @exclusif
    def generer_rapports():
        def faire():
            fichiers = services.generer_rapports(jeu())
            return f"{len(fichiers)} rapports générés : " + ", ".join(f.name for f in fichiers) + "."
        return action("Génération des rapports", faire, url_for("rapports"))

    @app.get("/rapports/<name>")
    def rapport_fichier(name):
        if name not in REPORT_FILES:
            abort(404, "Rapport inconnu.")
        cfg = jeu().config
        if not (cfg.reports_dir / name).is_file():
            abort(404, "Ce rapport n'a pas encore été généré pour le jeu actif.")
        return send_from_directory(cfg.reports_dir, name, as_attachment=True)

    @app.get("/historique", endpoint="historique")
    def historique_page():
        j = jeu()
        return render_template(
            "historique.html", active="historique", operations=historique.lister(racine()),
            colonnes_alertes=services.colonnes(services.executions_analyse(j), [("detectees", "alerte")]),
            colonnes_sup=services.colonnes(services.executions_supervision(j), [("up", "up"), ("down", "down"), ("error", "error")]),
            incidents_bars=services.bars(list(services.incident_counts(inc.load_incidents(j.config.incidents_path)).items()), "cyan"))

    @app.get("/parametres")
    def parametres():
        cfg = jeu().config
        return render_template("parametres.html", active="parametres", rules={"r1": cfg.r1, "r2": cfg.r2},
                               severities=[s.value for s in Severity])

    @app.post("/parametres")
    @exclusif
    def enregistrer_parametres():
        rules = {}
        for key in ("r1", "r2"):
            try:
                rules[key] = {
                    "enabled": request.form.get(f"{key}_enabled") == "on",
                    "failure_threshold": int(request.form.get(f"{key}_threshold", "")),
                    "window_minutes": int(request.form.get(f"{key}_window", "")),
                    "severity": request.form.get(f"{key}_severity", ""),
                }
            except ValueError:
                return repondre(f"{key.upper()} : seuil et fenêtre doivent être des nombres entiers.", "error",
                                url_for("parametres"))
        try:
            jeux.enregistrer_reglages(jeu(), rules)
        except ConfigError as exc:
            journaliser("Modification des paramètres", str(exc), succes=False)
            return repondre(f"Réglages refusés : {exc}", "error", url_for("parametres"))
        resume = ", ".join(f"{k.upper()} {v['failure_threshold']} échecs / {v['window_minutes']} min"
                           + ("" if v["enabled"] else " (désactivée)") for k, v in rules.items())
        journaliser("Modification des paramètres", resume)
        return repondre("Réglages enregistrés pour ce jeu : relancez l'analyse pour les appliquer.", "success",
                        url_for("parametres"))
