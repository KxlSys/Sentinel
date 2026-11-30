"""Application Flask d'ASSR Sentinel : 8 pages en lecture et 5 actions protégées.

Sécurité (adaptée à un outil interne) :
- toute action qui modifie des données est un POST protégé par un jeton CSRF ;
- les identifiants reçus (alerte, incident, fichier) sont vérifiés par une expression régulière ;
- en-têtes HTTP restrictifs (CSP sans script ni style en ligne, pas d'intégration en iframe) ;
- les données web (out/web/) sont séparées des données de la ligne de commande (out/).
"""

from __future__ import annotations

import os
import re
import secrets
from datetime import datetime, timezone
from pathlib import Path

from flask import Flask, abort, flash, redirect, render_template, request, send_from_directory, session, url_for
from werkzeug.exceptions import HTTPException

from src import __version__
from src import incidents as inc
from src.exceptions import AlertNotFoundError, ConfigError, IncidentNotFoundError, SentinelError
from src.inventory import filter_by_environment
from src.logs import compute_failure_stats, top_failing_ips
from src.models import ALLOWED_TRANSITIONS, Environment, IncidentStatus, Severity

from . import services

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = ROOT / "config.web.json"
REPORT_FILES = ("supervision.csv", "alertes-incidents.json", "resume.txt")
ALERT_ID = re.compile(r"^R[12]-[0-9a-f]{16}$")
INCIDENT_ID = re.compile(r"^INC-\d{4}$")
MAX_COMMENT = 200
#: Messages en français pour les erreurs HTTP levées sans message précis.
HTTP_MESSAGES = {
    400: "Requête invalide.",
    403: "Accès refusé.",
    404: "Page introuvable.",
    405: "Méthode non autorisée : cette action s'utilise depuis le bouton de la page.",
    413: "Requête trop volumineuse.",
}

PAGES = [  # (endpoint, libellé, icône) — menu latéral
    ("dashboard", "Tableau de bord", "grid"),
    ("inventaire", "Inventaire", "server"),
    ("supervision", "Supervision", "activity"),
    ("analyse", "Analyse SSH", "terminal"),
    ("alertes", "Alertes", "bell"),
    ("incidents", "Incidents", "shield"),
    ("rapports", "Rapports", "file"),
    ("parametres", "Paramètres R1 / R2", "sliders"),
]


def create_app(config_path: str | Path | None = None, secret_key: str | None = None) -> Flask:
    app = Flask(__name__)
    app.config["SENTINEL_CONFIG"] = Path(config_path or os.environ.get("SENTINEL_CONFIG") or DEFAULT_CONFIG).resolve()
    # Clé de signature des sessions : à fournir en production (SENTINEL_SECRET_KEY). À défaut, une clé
    # aléatoire est générée : les sessions (et jetons CSRF) sont alors perdues à chaque redémarrage.
    app.secret_key = secret_key or os.environ.get("SENTINEL_SECRET_KEY") or secrets.token_hex(32)
    app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Strict", MAX_CONTENT_LENGTH=16 * 1024)

    def config():
        return services.load_web_config(app.config["SENTINEL_CONFIG"])

    # ---------------- Sécurité ----------------

    def csrf_token() -> str:
        if "csrf" not in session:
            session["csrf"] = secrets.token_urlsafe(32)
        return session["csrf"]

    @app.before_request
    def check_csrf():
        if request.method == "POST":
            sent = request.form.get("csrf_token", "")
            if not sent or not secrets.compare_digest(sent, session.get("csrf", "")):
                abort(400, "Jeton de sécurité (CSRF) absent ou invalide : rechargez la page.")

    @app.after_request
    def security_headers(response):
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; "
            "form-action 'self'; frame-ancestors 'none'; base-uri 'self'")
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response

    # Variables globales des gabarits (visibles aussi dans les macros importées de _macros.html).
    app.jinja_env.globals.update(csrf_token=csrf_token, pages=PAGES, version=__version__)

    @app.errorhandler(SentinelError)
    def sentinel_error(exc):
        # Identifiant inexistant : 404 ; fichier absent ou invalide, autre erreur métier : 400.
        code = 404 if isinstance(exc, (IncidentNotFoundError, AlertNotFoundError)) else 400
        return render_template("erreur.html", title=f"Erreur {code}", message=str(exc)), code

    @app.errorhandler(HTTPException)
    def http_error(exc):
        # Toutes les erreurs HTTP (400, 403, 404, 405...) : page Sentinel en français.
        message = HTTP_MESSAGES.get(exc.code) if exc.description == type(exc).description else exc.description
        return render_template("erreur.html", title=f"Erreur {exc.code}", message=message or exc.description), exc.code

    @app.errorhandler(500)
    def server_error(exc):
        # Erreur imprévue : message générique, aucun détail technique envoyé au navigateur
        # (la trace complète est écrite dans le journal du serveur).
        return render_template("erreur.html", title="Erreur 500",
                               message="Erreur interne inattendue. L'incident a été consigné dans le journal du serveur."), 500

    # ---------------- Pages (lecture seule) ----------------

    @app.get("/")
    def dashboard():
        cfg = config()
        inv = services.load_inventory(cfg)
        report, sup_anomalies = services.load_supervision(cfg)
        log_result = services.parse_logs(cfg)
        alerts = inc.load_alerts(cfg.alerts_path)
        incidents = inc.load_incidents(cfg.incidents_path)
        return render_template(
            "dashboard.html", active="dashboard", inv=inv, report=report,
            donut=services.status_donut(report.overall), log=log_result, alerts=alerts,
            top=services.bars(top_failing_ips(log_result.events, 3), "red"),
            incident_counts=services.incident_counts(incidents),
            open_incidents=[i for i in incidents if i.status is not IncidentStatus.RESOLVED][:5],
            down=services.down_services(report),
            anomaly_total=len(inv.anomalies) + len(sup_anomalies) + len(log_result.unrecognized))

    @app.get("/inventaire")
    def inventaire():
        cfg = config()
        wanted = request.args.get("environnement", "")
        if wanted and wanted not in [e.value for e in Environment]:
            abort(400, f"Environnement inconnu : « {wanted} » (production ou test).")
        result = services.load_inventory(cfg)
        machines = result.machines
        if wanted:
            machines = filter_by_environment(machines, Environment(wanted))
        return render_template("inventaire.html", active="inventaire", result=result, machines=machines,
                               wanted=wanted, source=cfg.inventory_path.name)

    @app.get("/supervision")
    def supervision():
        cfg = config()
        report, anomalies = services.load_supervision(cfg)
        per_machine = [(machine_id, counts, services.status_donut(counts))
                       for machine_id, counts in report.per_machine.items()]
        return render_template("supervision.html", active="supervision", report=report, anomalies=anomalies,
                               donut=services.status_donut(report.overall), per_machine=per_machine)

    @app.get("/analyse")
    def analyse():
        cfg = config()
        result = services.parse_logs(cfg)
        stats = compute_failure_stats(result.events)
        users = sorted(stats.by_user.items(), key=lambda item: (-item[1], item[0]))
        return render_template("analyse.html", active="analyse", log=result, cfg=cfg,
                               detected=services.detect(cfg, result),
                               top=services.bars(top_failing_ips(result.events, 3), "red"),
                               users=services.bars(users, "cyan"),
                               files=[Path(f).name for f in result.files_read])

    @app.get("/alertes")
    def alertes():
        cfg = config()
        alerts = sorted(inc.load_alerts(cfg.alerts_path), key=lambda a: a.timestamp, reverse=True)
        converted = {i.alert_id: i.incident_id for i in inc.load_incidents(cfg.incidents_path)}
        return render_template("alertes.html", active="alertes", alerts=alerts, converted=converted,
                               severities=services.bars(services.severity_counts(alerts), "orange"))

    @app.get("/incidents")
    def incidents():
        cfg = config()
        items = inc.load_incidents(cfg.incidents_path)
        wanted = request.args.get("statut", "")
        if wanted and wanted not in [s.value for s in IncidentStatus]:
            abort(400, f"Statut inconnu : « {wanted} ».")
        shown = [i for i in items if not wanted or i.status.value == wanted]
        return render_template("incidents.html", active="incidents", incidents=shown, wanted=wanted,
                               counts=services.incident_counts(items))

    @app.get("/incidents/<incident_id>")
    def incident(incident_id: str):
        if not INCIDENT_ID.match(incident_id):
            abort(404, "Identifiant d'incident invalide.")
        cfg = config()
        item = inc.get_incident(inc.load_incidents(cfg.incidents_path), incident_id)
        return render_template("incident.html", active="incidents", incident=item,
                               next_statuses=sorted(ALLOWED_TRANSITIONS[item.status], key=lambda s: s.value))

    @app.get("/rapports")
    def rapports():
        cfg = config()
        files = [{"name": name, "size": (cfg.reports_dir / name).stat().st_size,
                  "date": datetime.fromtimestamp((cfg.reports_dir / name).stat().st_mtime)}
                 for name in REPORT_FILES if (cfg.reports_dir / name).is_file()]
        summary_path = cfg.reports_dir / "resume.txt"
        summary = summary_path.read_text(encoding="utf-8") if summary_path.is_file() else ""
        return render_template("rapports.html", active="rapports", files=files, summary=summary)

    @app.get("/rapports/<name>")
    def rapport_fichier(name: str):
        if name not in REPORT_FILES:
            abort(404, "Rapport inconnu.")
        cfg = config()
        if not (cfg.reports_dir / name).is_file():
            abort(404, "Ce rapport n'a pas encore été généré.")
        return send_from_directory(cfg.reports_dir, name, as_attachment=True)

    @app.get("/parametres")
    def parametres():
        cfg = config()
        return render_template("parametres.html", active="parametres", rules={"r1": cfg.r1, "r2": cfg.r2},
                               severities=[s.value for s in Severity])

    # ---------------- Actions (POST + jeton CSRF) ----------------

    @app.post("/analyse/lancer")
    def lancer_analyse():
        outcome = services.run_analysis(config())
        flash(f"Analyse terminée : {outcome.detected} alerte(s) détectée(s), {outcome.added} nouvelle(s) "
              f"enregistrée(s), {outcome.total} au total.", "success")
        return redirect(url_for("alertes"))

    @app.post("/alertes/<alert_id>/incident")
    def convertir(alert_id: str):
        if not ALERT_ID.match(alert_id):
            abort(404, "Identifiant d'alerte invalide.")
        cfg = config()
        alert = next((a for a in inc.load_alerts(cfg.alerts_path) if a.alert_id == alert_id), None)
        if alert is None:
            abort(404, "Alerte inconnue.")
        items = inc.load_incidents(cfg.incidents_path)
        try:
            created = inc.create_incident_from_alert(items, alert, datetime.now(timezone.utc))
        except SentinelError as exc:
            flash(str(exc), "error")
            return redirect(url_for("alertes"))
        inc.save_incidents(items, cfg.incidents_path)
        flash(f"Incident {created.incident_id} créé (OPEN).", "success")
        return redirect(url_for("incident", incident_id=created.incident_id))

    @app.post("/incidents/<incident_id>/statut")
    def changer_statut(incident_id: str):
        if not INCIDENT_ID.match(incident_id):
            abort(404, "Identifiant d'incident invalide.")
        cfg = config()
        comment = request.form.get("commentaire", "").strip()
        status_text = request.form.get("statut", "")
        if len(comment) > MAX_COMMENT:
            flash(f"Commentaire trop long ({len(comment)} caractères, {MAX_COMMENT} au maximum).", "error")
            return redirect(url_for("incident", incident_id=incident_id))
        if status_text not in [s.value for s in IncidentStatus]:
            flash("Statut inconnu.", "error")
            return redirect(url_for("incident", incident_id=incident_id))
        items = inc.load_incidents(cfg.incidents_path)
        try:
            inc.change_status(items, incident_id, IncidentStatus(status_text), datetime.now(timezone.utc), comment)
        except SentinelError as exc:
            flash(str(exc), "error")
            return redirect(url_for("incident", incident_id=incident_id))
        inc.save_incidents(items, cfg.incidents_path)
        flash(f"{incident_id} : statut {status_text} enregistré.", "success")
        return redirect(url_for("incident", incident_id=incident_id))

    @app.post("/rapports/generer")
    def generer_rapports():
        files = services.generate_reports(config())
        flash(f"{len(files)} rapports générés.", "success")
        return redirect(url_for("rapports"))

    @app.post("/parametres")
    def enregistrer_parametres():
        rules = {}
        for key in services.RULE_KEYS:
            try:
                rules[key] = {
                    "enabled": request.form.get(f"{key}_enabled") == "on",
                    "failure_threshold": int(request.form.get(f"{key}_threshold", "")),
                    "window_minutes": int(request.form.get(f"{key}_window", "")),
                    "severity": request.form.get(f"{key}_severity", ""),
                }
            except ValueError:
                flash(f"{key.upper()} : seuil et fenêtre doivent être des nombres entiers.", "error")
                return redirect(url_for("parametres"))
        try:
            services.save_rule_settings(app.config["SENTINEL_CONFIG"], rules)
        except ConfigError as exc:
            flash(f"Réglages refusés : {exc}", "error")
            return redirect(url_for("parametres"))
        flash("Réglages enregistrés : relancez l'analyse pour les appliquer aux alertes.", "success")
        return redirect(url_for("parametres"))

    return app
