"""Tests de l'interface web (v1.2) : pages, actions, imports, jeux de données, historique, sécurité.

Ils nécessitent Flask (python -m pip install -r requirements.txt). Sans Flask, ils sont IGNORÉS
(skip) : la ligne de commande, elle, n'en dépend pas. Chaque test travaille dans une copie
temporaire du projet ; les chiffres attendus sont ceux des jeux fournis (démonstration, inédit,
exemples_import).
"""

from __future__ import annotations

import hashlib
import html
import importlib.util
import io
import json
import re
import shutil
import tempfile
import threading
import unittest
from pathlib import Path

from tests._helpers import ROOT

HAS_FLASK = importlib.util.find_spec("flask") is not None
TOKEN = "jeton-de-test"
EXEMPLES = ROOT / "exemples_import"


def empreinte_dossier(dossier: Path) -> str:
    somme = hashlib.sha256()
    for fichier in sorted(p for p in dossier.rglob("*") if p.is_file()):
        somme.update(fichier.relative_to(dossier).as_posix().encode() + fichier.read_bytes())
    return somme.hexdigest()


@unittest.skipUnless(HAS_FLASK, "Flask n'est pas installé (interface web facultative)")
class WebTestCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.folder = Path(self._tmp.name)
        shutil.copy(ROOT / "config.web.json", self.folder / "config.web.json")
        shutil.copytree(ROOT / "data", self.folder / "data")
        shutil.copytree(ROOT / "donnees_inedites", self.folder / "donnees_inedites")
        self.app, self.client = self.demarrer()

    def demarrer(self):
        """Crée l'application (un appel = un « redémarrage » du serveur sur les mêmes fichiers)."""
        from web import create_app

        app = create_app(self.folder / "config.web.json", secret_key="cle-de-test")
        app.testing = True
        client = app.test_client()
        with client.session_transaction() as session:
            session["csrf"] = TOKEN
        return app, client

    def tearDown(self):
        self._tmp.cleanup()

    def get(self, url, code=200):
        response = self.client.get(url)
        self.assertEqual(response.status_code, code, url)
        return html.unescape(response.get_data(as_text=True))

    def post(self, url, **data):
        # Texte décodé : les caractères spéciaux sont échappés dans le HTML (protection contre l'injection).
        response = self.client.post(url, data={"csrf_token": TOKEN, **data}, follow_redirects=True)
        return html.unescape(response.get_data(as_text=True))

    def ajax(self, url, **data):
        response = self.client.post(url, data={"csrf_token": TOKEN, **data}, headers={"X-Requested-With": "fetch"})
        return response.status_code, response.get_json()

    def importer(self, type_fichier, nom, contenu=None, client=None, jeton=TOKEN):
        contenu = (EXEMPLES / nom).read_bytes() if contenu is None else contenu
        return (client or self.client).post("/sources/importer", content_type="multipart/form-data",
                                            data={"csrf_token": jeton, "type": type_fichier, "fichier": (io.BytesIO(contenu), nom)})

    def importer_et_activer(self, type_fichier, nom):
        response = self.importer(type_fichier, nom)
        identifiant = response.headers["Location"].rsplit("/", 1)[1]
        self.post(f"/sources/{identifiant}/activer")
        return identifiant

    def jeu_importe_complet(self):
        for type_fichier, nom in (("inventory", "inventaire-annexe.csv"), ("scenario", "scenario-annexe.json"),
                                  ("log", "auth-annexe.log")):
            self.importer_et_activer(type_fichier, nom)

    def web(self, *parts):
        return self.folder.joinpath("out", "web", *parts)

    def resultats(self, cle, nom):
        return self.web("jeux", cle, nom)

    def historique(self):
        return json.loads(self.web("historique.json").read_text(encoding="utf-8"))


class PagesTest(WebTestCase):
    def test_all_pages_show_real_engine_results(self):
        self.post("/supervision/lancer")
        self.post("/analyse/lancer")
        expectations = {
            "/": ["machines valides", "services supervisés", "57 %", "203.0.113.45", "Actions rapides"],
            "/inventaire": ["srv-web-01", "DUPLICATE_ID", "192.0.2.300"],
            "/supervision": ["57 %", "connexion refusée (simulée)", "UNKNOWN_TARGET"],
            "/analyse": ["41", "203.0.113.45", "198.51.100.99", "deploy"],
            "/alertes": ["Aucune alerte enregistrée"],
            "/incidents": ["Aucun incident"],
            "/rapports": ["Aucun rapport"],
            "/parametres": ['name="r1_threshold"', 'value="5"'],
            "/sources": ["Déposez un fichier ici", "aucun fichier actif"],
            "/historique": ["Supervision", "Analyse SSH"],
        }
        for url, texts in expectations.items():
            with self.subTest(url=url):
                page = self.get(url)
                for text in texts:
                    self.assertIn(text, page)

    def test_empty_states_before_any_execution(self):
        page = self.get("/")
        self.assertIn("supervision non lancée", page)
        self.assertIn("Aucune supervision pour ce jeu", page)
        self.assertIn("Aucune analyse enregistrée pour ce jeu", page)
        self.assertNotIn("57 %", page)  # aucune valeur affichée avant une exécution réelle

    def test_navigation_menu_and_active_dataset_in_header(self):
        page = self.get("/")
        for label in ("Tableau de bord", "Sources de données", "Inventaire", "Supervision", "Analyse SSH", "Alertes",
                      "Incidents", "Rapports", "Historique", "Paramètres R1 / R2"):
            self.assertIn(label, page)
        self.assertIn('aria-current="page"', page)
        self.assertRegex(page, r'class="dataset-name"[^>]*>Données de démonstration<')
        self.assertIn('<option value="import" disabled>', page)  # jeu importé incomplet

    def test_environment_filter_and_invalid_value(self):
        page = self.get("/inventaire?environnement=test")
        self.assertIn("srv-test-01", page)
        self.assertNotIn("srv-db-01", page)
        self.get("/inventaire?environnement=staging", code=400)

    def test_filters_on_supervision_analysis_alerts_and_incidents(self):
        self.post("/supervision/lancer")
        down = self.get("/supervision?statut=DOWN")
        self.assertIn("connexion refusée (simulée)", down)
        self.assertNotIn(">UP</span></td>", down)
        self.get("/supervision?statut=PEUT-ETRE", code=400)
        failures = self.get("/analyse?resultat=FAILURE&ip=203.0.113.45")
        self.assertNotIn(">SUCCESS<", failures)
        self.get("/analyse?resultat=OUI", code=400)
        self.post("/actions/analyser")
        self.assertIn("Alertes enregistrées (1 / 4)", self.get("/alertes?regle=R2"))
        self.assertIn("Aucune alerte ne correspond", self.get("/alertes?q=introuvable"))
        self.get("/alertes?gravite=URGENT", code=400)
        self.assertIn("Aucun incident pour ces filtres", self.get("/incidents?q=xyz"))

    def test_security_headers(self):
        response = self.client.get("/")
        csp = response.headers["Content-Security-Policy"]
        self.assertIn("script-src 'self'", csp)
        self.assertIn("connect-src 'self'", csp)
        self.assertNotIn("unsafe-inline", csp)
        self.assertEqual(response.headers["X-Frame-Options"], "DENY")
        self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")

    def test_mobile_layout_is_declared(self):
        page = self.get("/")
        self.assertIn('name="viewport" content="width=device-width, initial-scale=1"', page)
        self.assertNotIn("style=", page)  # aucun style en ligne (CSP)
        css = (ROOT / "web" / "static" / "style.css").read_text(encoding="utf-8")
        self.assertIn("@media (max-width: 900px)", css)
        self.assertIn(".grid.kpis { grid-template-columns: repeat(2, minmax(0, 1fr))", css)


class SupervisionAnalyseTest(WebTestCase):
    def test_post_without_csrf_token_is_refused_and_changes_nothing(self):
        for url in ("/supervision/lancer", "/analyse/lancer", "/jeu", "/actions/tout"):
            with self.subTest(url=url):
                self.assertEqual(self.client.post(url).status_code, 400)
        self.assertFalse(self.web("jeux").exists())

    def test_supervision_on_demand_is_timestamped_and_refreshes_kpis(self):
        code, data = self.ajax("/supervision/lancer")
        self.assertEqual(code, 200)
        self.assertTrue(data["ok"])
        self.assertIn("4 UP, 2 DOWN, 1 ERROR, disponibilité 57 %", data["message"])
        saved = json.loads(self.resultats("demo", "supervision.json").read_text(encoding="utf-8"))
        self.assertRegex(saved["derniere"]["date"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\+00:00$")
        self.assertEqual(len(saved["executions"]), 1)
        page = self.get("/")
        self.assertIn("4 UP · 2 DOWN · 1 ERROR", page)
        self.assertNotIn("supervision non lancée", page)
        self.ajax("/supervision/lancer")  # même scénario : même résultat (aucune variation aléatoire)
        saved = json.loads(self.resultats("demo", "supervision.json").read_text(encoding="utf-8"))
        self.assertEqual([(e["up"], e["down"], e["error"]) for e in saved["executions"]], [(4, 2, 1)] * 2)

    def test_analysis_then_save_alerts_without_duplicates(self):
        self.assertIn("4 alerte(s) détectée(s) dont 4 non encore enregistrée(s)", self.post("/analyse/lancer"))
        self.assertFalse(self.resultats("demo", "alerts.json").exists())  # rien n'est enregistré à l'analyse
        self.assertIn("4 nouvelle(s), 4 au total", self.post("/analyse/enregistrer"))
        self.assertIn("0 nouvelle(s), 4 au total", self.post("/analyse/enregistrer"))
        self.assertIn("0 nouvelle(s) enregistrée(s), 4 au total", self.post("/actions/analyser"))
        self.assertFalse((self.folder / "out" / "alerts.json").exists())  # données de la CLI intactes

    def test_saving_requires_a_current_analysis(self):
        code, data = self.ajax("/analyse/enregistrer")
        self.assertEqual(code, 400)
        self.assertIn("lancez d'abord l'analyse", data["message"])
        self.post("/analyse/lancer")
        self.post("/parametres", **SettingsTest.FORM)  # seuils modifiés → analyse obsolète
        self.assertIn("obsolète", self.get("/analyse"))
        self.assertIn("relancez-la", self.ajax("/analyse/enregistrer")[1]["message"])

    def test_obsolete_supervision_when_input_file_changes(self):
        self.post("/supervision/lancer")
        self.assertNotIn(">obsolète<", self.get("/supervision"))
        scenario = self.folder / "data" / "scenarios.json"
        scenario.write_text(scenario.read_text(encoding="utf-8") + "\n", encoding="utf-8")
        self.assertIn(">obsolète<", self.get("/supervision"))

    def test_refresh_all_quick_action(self):
        code, data = self.ajax("/actions/tout")
        self.assertEqual(code, 200)
        self.assertIn("7 service(s) contrôlé(s)", data["message"])
        self.assertIn("4 nouvelle(s)", data["message"])
        for nom in ("supervision.json", "analyses.json", "alerts.json"):
            self.assertTrue(self.resultats("demo", nom).is_file(), nom)


class AlertesIncidentsTest(WebTestCase):
    def alert_id(self):
        self.post("/actions/analyser")
        return re.search(r"/alertes/(R[12]-[0-9a-f]{16})/incident", self.get("/alertes")).group(1)

    def test_convert_alert_once_then_refuse_duplicate(self):
        alert_id = self.alert_id()
        self.assertIn("Incident INC-0001 créé", self.post(f"/alertes/{alert_id}/incident"))
        self.assertIn("a déjà l'incident INC-0001", self.post(f"/alertes/{alert_id}/incident"))
        data = json.loads(self.resultats("demo", "incidents.json").read_text(encoding="utf-8"))
        self.assertEqual(len(data["incidents"]), 1)

    def test_status_transitions_and_validation(self):
        self.post(f"/alertes/{self.alert_id()}/incident")
        self.assertIn("transition OPEN -> RESOLVED interdite", self.post("/incidents/INC-0001/statut", statut="RESOLVED"))
        self.assertIn("Commentaire trop long", self.post("/incidents/INC-0001/statut", statut="IN_PROGRESS",
                                                         commentaire="x" * 201))
        self.assertIn("Statut inconnu", self.post("/incidents/INC-0001/statut", statut="CLOSED"))
        page = self.post("/incidents/INC-0001/statut", statut="IN_PROGRESS", commentaire="IP bloquée")
        self.assertIn("statut IN_PROGRESS enregistré", page)
        self.assertIn("« IP bloquée »", self.get("/incidents/INC-0001"))  # relu depuis le fichier JSON

    def test_unknown_or_malformed_identifiers_give_404(self):
        self.get("/incidents/INC-0042", code=404)
        self.get("/incidents/abc", code=404)
        self.get("/sources/../../etc", code=404)
        self.get("/sources/zzzzzzzzzzzz", code=404)
        self.assertEqual(self.client.post("/alertes/R1-0000000000000000/incident",
                                          data={"csrf_token": TOKEN}).status_code, 404)

    def test_reports_generation_and_restricted_download(self):
        self.assertIn("3 rapports générés", self.post("/rapports/generer"))
        for name in ("supervision.csv", "alertes-incidents.json", "resume.txt"):
            self.assertTrue(self.resultats("demo", "rapports/" + name).is_file(), name)
        self.assertEqual(self.client.get("/rapports/resume.txt").status_code, 200)
        self.get("/rapports/config.web.json", code=404)

    def test_concurrent_incident_creation_gives_unique_identifiers(self):
        self.post("/actions/analyser")
        ids = re.findall(r"/alertes/(R[12]-[0-9a-f]{16})/incident", self.get("/alertes"))
        self.assertEqual(len(ids), 4)
        codes = []

        def creer(alert_id):
            client = self.app.test_client()
            with client.session_transaction() as session:
                session["csrf"] = TOKEN
            codes.append(client.post(f"/alertes/{alert_id}/incident", data={"csrf_token": TOKEN}).status_code)

        threads = [threading.Thread(target=creer, args=(i,)) for i in ids]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(codes, [302] * 4)
        data = json.loads(self.resultats("demo", "incidents.json").read_text(encoding="utf-8"))
        self.assertEqual(sorted(i["incident_id"] for i in data["incidents"]), ["INC-0001", "INC-0002", "INC-0003", "INC-0004"])
        self.assertEqual(len({i["alert_id"] for i in data["incidents"]}), 4)


class ImportTest(WebTestCase):
    def test_valid_files_are_validated_with_details_and_preview(self):
        cas = [("inventory", "inventaire-annexe.csv", "3 machine(s) valide(s), 5 service(s)", "srv-annexe-web", 1),
               ("scenario", "scenario-annexe.json", "5 résultat(s) de supervision valide(s)", "partage indisponible", 0),
               ("log", "auth-annexe.log", "15 ligne(s), 13 événement(s) SSH reconnu(s)", "198.51.100.23", 2)]
        for type_fichier, nom, resume, apercu, anomalies in cas:
            with self.subTest(nom=nom):
                response = self.importer(type_fichier, nom)
                self.assertEqual(response.status_code, 302)
                page = self.get(response.headers["Location"])
                for texte in (nom, resume, apercu, "Activer ce fichier", "valide"):
                    self.assertIn(texte, page)
        registre = json.loads(self.web("imports", "registre.json").read_text(encoding="utf-8"))
        self.assertEqual([e["nb_anomalies"] for e in registre["fichiers"]], [1, 0, 2])
        self.assertEqual(registre["actifs"], {})  # rien n'est activé sans action explicite
        self.assertNotIn(str(self.folder), json.dumps(registre))  # aucun chemin serveur mémorisé

    def test_invalid_file_is_rejected_and_never_replaces_active_data(self):
        actif = self.importer_et_activer("scenario", "scenario-annexe.json")
        response = self.importer("scenario", "invalide-scenario.json")
        page = self.get(response.headers["Location"])
        self.assertIn("rejeté", page)
        self.assertIn("JSON invalide", page)
        self.assertNotIn("Activer ce fichier", page)
        rejete = response.headers["Location"].rsplit("/", 1)[1]
        self.assertIn("a été rejeté", self.post(f"/sources/{rejete}/activer"))
        registre = json.loads(self.web("imports", "registre.json").read_text(encoding="utf-8"))
        self.assertEqual(registre["actifs"]["scenario"], actif)
        self.assertEqual(len(list(self.web("imports", "fichiers").iterdir())), 1)  # le fichier rejeté est supprimé
        self.assertFalse(self.historique()["operations"][-2]["succes"])

    def test_unicode_digit_port_gives_anomaly_not_error_500(self):
        """ANO-AUDIT-002 : un port « ² » donnait une erreur 500 et laissait un fichier orphelin."""
        actif = self.importer_et_activer("inventory", "inventaire-annexe.csv")
        contenu = ("machine_id,name,ip,environment,service_name,port,timeout\n"
                   "m1,web,192.0.2.1,test,ssh,²,3\nm2,db,192.0.2.2,test,ssh,22,3\n").encode("utf-8")
        response = self.importer("inventory", "port-exposant.csv", contenu)
        self.assertEqual(response.status_code, 302)
        page = self.get(response.headers["Location"])
        for texte in ("1 machine(s) valide(s)", "INVALID_SERVICE", "port invalide : ²"):
            self.assertIn(texte, page)
        registre = json.loads(self.web("imports", "registre.json").read_text(encoding="utf-8"))
        self.assertEqual(registre["actifs"]["inventory"], actif)  # données actives conservées
        stockes = {e["fichier"] for e in registre["fichiers"]}
        self.assertEqual({p.name for p in self.web("imports", "fichiers").iterdir()}, stockes)  # aucun orphelin

    def test_unexpected_validation_error_leaves_no_orphan_file(self):
        from unittest import mock

        with mock.patch("src.inventory.load_inventory", side_effect=RuntimeError("panne simulée")):
            with self.assertRaises(RuntimeError):  # l'erreur reste signalée (mode test : non convertie en 500)
                self.importer("inventory", "inventaire-annexe.csv")
        self.assertEqual(list(self.web("imports", "fichiers").iterdir()), [])
        self.assertFalse(self.web("imports", "registre.json").exists())

    def test_refused_before_validation(self):
        cas = [("scenario", "programme.exe", b"MZ", "extension non autorisée"),
               ("log", "journal.log", b"\x00\x01\xff\xfe", "non textuel"),
               ("log", "journal.log", b"abc\x00def", "binaire refusé"),
               ("inconnu", "a.csv", b"x", "type de fichier inconnu"),
               ("log", "gros.log", b"a" * (1024 * 1024 + 1), "trop volumineux")]
        for type_fichier, nom, contenu, message in cas:
            with self.subTest(message=message):
                response = self.importer(type_fichier, nom, contenu)
                self.assertEqual(response.status_code, 302)
                self.assertIn(message, html.unescape(self.client.get(response.headers["Location"]).get_data(as_text=True)))
        self.assertFalse(self.web("imports", "fichiers").exists())

    def test_request_size_limits(self):
        response = self.importer("log", "enorme.log", b"a" * (2 * 1024 * 1024))
        self.assertEqual(response.status_code, 302)  # 413 transformé en message clair
        self.assertIn("Fichier trop volumineux", html.unescape(self.client.get("/sources").get_data(as_text=True)))
        # Les autres routes gardent la limite de 16 Kio.
        response = self.client.post("/parametres", data={"csrf_token": TOKEN, "bourrage": "x" * 20000})
        self.assertEqual(response.status_code, 413)

    def test_csrf_is_required_for_import(self):
        self.assertEqual(self.importer("log", "auth-annexe.log", jeton="faux").status_code, 400)
        self.assertFalse(self.web("imports").exists())

    def test_path_traversal_and_markup_in_file_name_are_neutralised(self):
        contenu = (EXEMPLES / "auth-annexe.log").read_bytes()
        for nom in ("../../../config.web.json.log", "..\\..\\evil.log", "<script>alert(1)</script>.log"):
            with self.subTest(nom=nom):
                response = self.importer("log", nom, contenu)
                page = self.client.get(response.headers["Location"]).get_data(as_text=True)
                self.assertNotIn("<script>alert(1)", page)
        stockes = [p.name for p in self.web("imports", "fichiers").iterdir()]
        self.assertEqual(len(stockes), 3)
        self.assertTrue(all(re.fullmatch(r"[0-9a-f]{12}\.log", n) for n in stockes), stockes)
        self.assertEqual(sorted(p.name for p in self.folder.iterdir()), ["config.web.json", "data", "donnees_inedites", "out"])

    def test_data_folders_are_never_modified(self):
        avant = empreinte_dossier(self.folder / "data"), empreinte_dossier(self.folder / "donnees_inedites")
        self.jeu_importe_complet()
        self.post("/jeu", jeu="import")
        self.post("/actions/tout")
        self.post("/rapports/generer")
        self.post("/jeu", jeu="inedit")
        self.post("/actions/tout")
        apres = empreinte_dossier(self.folder / "data"), empreinte_dossier(self.folder / "donnees_inedites")
        self.assertEqual(avant, apres)


class JeuxTest(WebTestCase):
    def test_switch_to_unseen_dataset_changes_indicators(self):
        self.post("/actions/tout")
        demo = self.get("/")
        self.assertIn("4 UP · 2 DOWN · 1 ERROR", demo)
        page = self.post("/jeu", jeu="inedit")
        self.assertIn("Jeu actif : Données inédites", page)
        self.assertRegex(page, r'class="dataset-name"[^>]*>Données inédites<')
        self.assertIn("supervision non lancée", page)  # aucun résultat de la démonstration repris
        self.post("/supervision/lancer")
        self.assertIn("3 UP · 2 DOWN · 2 ERROR", self.get("/"))
        self.assertIn("43 %", self.get("/supervision"))
        self.assertEqual(self.historique()["operations"][-2]["action"], "Changement de jeu de données")

    def test_results_are_isolated_per_dataset(self):
        self.post("/actions/analyser")
        self.assertIn("Alertes enregistrées (4)", self.get("/alertes"))
        self.post("/jeu", jeu="inedit")
        self.assertIn("Aucune alerte enregistrée pour ce jeu", self.get("/alertes"))
        self.post("/actions/analyser")
        inedit = json.loads(self.resultats("inedit", "alerts.json").read_text(encoding="utf-8"))
        demo = json.loads(self.resultats("demo", "alerts.json").read_text(encoding="utf-8"))
        self.assertEqual(len(demo["alerts"]), 4)
        self.assertFalse({a["alert_id"] for a in demo["alerts"]} & {a["alert_id"] for a in inedit["alerts"]})
        self.post("/jeu", jeu="demo")
        self.assertIn("Alertes enregistrées (4)", self.get("/alertes"))  # historique du jeu conservé

    def test_incomplete_import_dataset_cannot_be_selected(self):
        self.importer_et_activer("inventory", "inventaire-annexe.csv")
        page = self.post("/jeu", jeu="import")
        self.assertIn("jeu importé incomplet", page)
        self.assertIn("scénario de supervision, journal SSH", page)
        self.assertRegex(self.get("/"), r'class="dataset-name"[^>]*>Données de démonstration<')
        self.assertEqual(self.client.post("/jeu", data={"csrf_token": TOKEN, "jeu": "autre"}).status_code, 400)

    def test_imported_dataset_full_processing(self):
        self.jeu_importe_complet()
        page = self.post("/jeu", jeu="import")
        self.assertIn("Données importées (inventaire-annexe.csv, scenario-annexe.json, auth-annexe.log)", page)
        code, data = self.ajax("/actions/tout")
        self.assertEqual(code, 200, data)
        self.assertIn("5 service(s) contrôlé(s) (3 UP, 1 DOWN, 1 ERROR)", data["message"])
        self.assertIn("3 alerte(s) détectée(s), 3 nouvelle(s)", data["message"])
        self.post("/rapports/generer")
        cle = next(p.name for p in self.web("jeux").iterdir() if p.name.startswith("import-"))
        self.assertTrue(self.resultats(cle, "rapports/resume.txt").is_file())
        resume = self.client.get("/rapports/resume.txt").get_data(as_text=True)
        self.assertIn("203.0.113.77", resume)
        self.assertNotIn("203.0.113.45", resume)  # aucune donnée de la démonstration

    def test_state_persists_after_restart(self):
        self.post("/jeu", jeu="inedit")
        self.post("/actions/tout")
        self.app, self.client = self.demarrer()  # nouveau processus applicatif, mêmes fichiers
        page = self.get("/")
        self.assertRegex(page, r'class="dataset-name"[^>]*>Données inédites<')
        self.assertIn("3 UP · 2 DOWN · 2 ERROR", page)
        self.assertIn("Actualisation complète", self.get("/historique"))

    def test_v11_web_data_is_copied_into_demo_dataset(self):
        ancien = self.web("alerts.json")
        ancien.parent.mkdir(parents=True)
        ancien.write_text('{"version": 1, "alerts": []}', encoding="utf-8")
        self.get("/")
        self.assertTrue(self.resultats("demo", "alerts.json").is_file())
        self.assertTrue(ancien.is_file())  # original conservé
        self.assertEqual(self.historique()["operations"][0]["action"], "Reprise des données v1.1")


class HistoriqueTest(WebTestCase):
    def test_operations_record_real_results_success_and_failure(self):
        self.post("/supervision/lancer")
        self.post("/analyse/enregistrer")  # échec : aucune analyse
        ops = self.historique()["operations"]
        self.assertEqual([(o["action"], o["succes"]) for o in ops],
                         [("Supervision", True), ("Enregistrement des alertes", False)])
        self.assertEqual(ops[0]["jeu"], "Données de démonstration")
        self.assertIn("4 UP, 2 DOWN, 1 ERROR", ops[0]["resultat"])
        page = self.get("/historique")
        self.assertIn("succès", page)
        self.assertIn("échec", page)

    def test_history_keeps_the_last_50_operations(self):
        from web import historique

        for i in range(60):
            historique.ajouter(self.web(), f"op {i}", "jeu", "ok")
        ops = self.historique()["operations"]
        self.assertEqual(len(ops), 50)
        self.assertEqual(ops[0]["action"], "op 10")

    def test_concurrent_writes_keep_a_valid_history(self):
        from web import historique

        threads = [threading.Thread(target=lambda n=n: [historique.ajouter(self.web(), f"t{n}", "jeu", "ok") for _ in range(5)])
                   for n in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(len(self.historique()["operations"]), 40)  # aucune écriture perdue, JSON valide


class ErrorPagesTest(WebTestCase):
    """400, 403, 404, 405 et 500 : page Sentinel en français, sans détail technique."""

    def setUp(self):
        super().setUp()
        from flask import abort
        from web import create_app

        self.prod = create_app(self.folder / "config.web.json", secret_key="cle-de-test")
        self.prod.config["PROPAGATE_EXCEPTIONS"] = False  # comportement de production

        @self.prod.get("/essai-403")
        def forbidden():
            abort(403)

        @self.prod.get("/essai-500")
        def crash():
            raise RuntimeError("détail interne à ne jamais afficher")

        self.prod.logger.disabled = True  # la trace attendue n'encombre pas la sortie des tests
        self.prod_client = self.prod.test_client()

    def test_error_codes_render_the_sentinel_error_page(self):
        cases = [("/essai-403", 403, "Accès refusé"), ("/page-inconnue", 404, "Page introuvable"),
                 ("/analyse/lancer", 405, "Méthode non autorisée"), ("/inventaire?environnement=x", 400, "Environnement inconnu")]
        for url, code, text in cases:
            with self.subTest(url=url):
                response = self.prod_client.get(url)
                body = html.unescape(response.get_data(as_text=True))
                self.assertEqual(response.status_code, code)
                self.assertIn(f"Erreur {code}", body)
                self.assertIn(text, body)
                self.assertIn("Content-Security-Policy", response.headers)

    def test_unexpected_error_gives_generic_500_without_details(self):
        response = self.prod_client.get("/essai-500")
        body = html.unescape(response.get_data(as_text=True))
        self.assertEqual(response.status_code, 500)
        self.assertIn("Erreur interne inattendue", body)
        self.assertNotIn("détail interne", body)
        self.assertNotIn("Traceback", body)

    def test_malformed_incident_id_gives_clear_error(self):
        """ANO-AUDIT-003 : pas d'erreur 500, fichier jamais modifié."""
        fichier = self.resultats("demo", "incidents.json")
        fichier.parent.mkdir(parents=True, exist_ok=True)
        fichier.write_text(json.dumps({"version": 1, "incidents": [{
            "incident_id": "INC-ABC", "alert_id": None, "description": "test", "severity": "HIGH",
            "status": "OPEN", "created_at": "2026-12-01T10:00:00+01:00", "updated_at": "2026-12-01T10:00:00+01:00",
            "history": [{"from": None, "to": "OPEN", "at": "2026-12-01T10:00:00+01:00", "comment": "création"}]}]}),
            encoding="utf-8")
        avant = fichier.read_bytes()
        page = self.get("/incidents", code=400)
        self.assertIn("identifiant d'incident invalide", page)
        self.assertEqual(fichier.read_bytes(), avant)

class SettingsTest(WebTestCase):
    FORM = {"r1_enabled": "on", "r1_threshold": "7", "r1_window": "10", "r1_severity": "HIGH",
            "r2_enabled": "on", "r2_threshold": "5", "r2_window": "10", "r2_severity": "CRITICAL"}

    def test_valid_settings_change_detection_without_touching_config_file(self):
        original = (self.folder / "config.web.json").read_text(encoding="utf-8")
        self.assertIn("Réglages enregistrés", self.post("/parametres", **self.FORM))
        self.assertTrue(self.resultats("demo", "parametres.json").is_file())
        self.assertEqual((self.folder / "config.web.json").read_text(encoding="utf-8"), original)
        # Seuil R1 = 7 : seule 203.0.113.45 a 6 échecs, aucune IP n'atteint 7 → plus d'alerte R1.
        self.assertIn("1 alerte(s) détectée(s)", self.post("/analyse/lancer"))

    def test_settings_are_per_dataset(self):
        self.post("/parametres", **self.FORM)
        self.post("/jeu", jeu="inedit")
        self.assertIn('name="r2_threshold" min="1" max="10000" step="1" required value="3"', self.get("/parametres"))

    def test_invalid_settings_are_refused_and_not_saved(self):
        for field, value in (("r1_threshold", "0"), ("r1_window", "abc"), ("r2_severity", "URGENT")):
            with self.subTest(field=field):
                page = self.post("/parametres", **{**self.FORM, field: value})
                self.assertTrue("Réglages refusés" in page or "nombres entiers" in page)
                self.assertFalse(self.resultats("demo", "parametres.json").exists())

    def test_corrupted_settings_file_gives_clear_error(self):
        self.resultats("demo", "parametres.json").parent.mkdir(parents=True)
        self.resultats("demo", "parametres.json").write_text("{", encoding="utf-8")
        page = self.get("/", code=400)
        self.assertIn("illisible", page)
        self.assertIn("parametres.json", page)
        self.assertEqual(self.resultats("demo", "parametres.json").read_text(encoding="utf-8"), "{")  # jamais écrasé



if __name__ == "__main__":
    unittest.main()
