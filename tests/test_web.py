"""Tests de l'interface web (v1.1) : pages, actions, validation, sécurité et isolation des données.

Ils nécessitent Flask (python -m pip install -r requirements.txt). Sans Flask, ils sont IGNORÉS
(skip) : la ligne de commande, elle, n'en dépend pas. Chaque test travaille dans une copie
temporaire du projet ; les chiffres attendus sont ceux du jeu de démonstration.
"""

from __future__ import annotations

import html
import importlib.util
import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path

from tests._helpers import ROOT

HAS_FLASK = importlib.util.find_spec("flask") is not None
TOKEN = "jeton-de-test"


@unittest.skipUnless(HAS_FLASK, "Flask n'est pas installé (interface web facultative)")
class WebTestCase(unittest.TestCase):
    def setUp(self):
        from web import create_app

        self._tmp = tempfile.TemporaryDirectory()
        self.folder = Path(self._tmp.name)
        shutil.copy(ROOT / "config.web.json", self.folder / "config.web.json")
        shutil.copytree(ROOT / "data", self.folder / "data")
        self.app = create_app(self.folder / "config.web.json", secret_key="cle-de-test")
        self.app.testing = True
        self.client = self.app.test_client()
        with self.client.session_transaction() as session:
            session["csrf"] = TOKEN

    def tearDown(self):
        self._tmp.cleanup()

    def get(self, url, code=200):
        response = self.client.get(url)
        self.assertEqual(response.status_code, code, url)
        return response.get_data(as_text=True)

    def post(self, url, **data):
        # Texte décodé : les caractères spéciaux sont échappés dans le HTML (protection contre l'injection).
        response = self.client.post(url, data={"csrf_token": TOKEN, **data}, follow_redirects=True)
        return html.unescape(response.get_data(as_text=True))

    def web_file(self, name):
        return self.folder / "out" / "web" / name


class PagesTest(WebTestCase):
    def test_all_pages_show_real_engine_results(self):
        expectations = {
            "/": ["machines valides", "services supervisés", "203.0.113.45"],
            "/inventaire": ["srv-web-01", "DUPLICATE_ID", "192.0.2.300"],
            "/supervision": ["57 %", "connexion refusée (simulée)", "UNKNOWN_TARGET"],
            "/analyse": ["41", "203.0.113.45", "198.51.100.99", "deploy"],
            "/alertes": ["Aucune alerte enregistrée"],
            "/incidents": ["Aucun incident"],
            "/rapports": ["Aucun rapport"],
            "/parametres": ['name="r1_threshold"', 'value="5"'],
        }
        for url, texts in expectations.items():
            with self.subTest(url=url):
                html = self.get(url)
                for text in texts:
                    self.assertIn(text, html)

    def test_navigation_menu_lists_the_eight_pages(self):
        html = self.get("/")
        for label in ("Tableau de bord", "Inventaire", "Supervision", "Analyse SSH", "Alertes", "Incidents",
                      "Rapports", "Paramètres R1 / R2"):
            self.assertIn(label, html)
        self.assertIn('aria-current="page"', html)

    def test_environment_filter_and_invalid_value(self):
        html = self.get("/inventaire?environnement=test")
        self.assertIn("srv-test-01", html)
        self.assertNotIn("srv-db-01", html)
        self.get("/inventaire?environnement=staging", code=400)

    def test_security_headers(self):
        response = self.client.get("/")
        self.assertIn("script-src 'self'", response.headers["Content-Security-Policy"])
        self.assertEqual(response.headers["X-Frame-Options"], "DENY")
        self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")


class ActionsTest(WebTestCase):
    def test_post_without_csrf_token_is_refused_and_changes_nothing(self):
        response = self.client.post("/analyse/lancer")
        self.assertEqual(response.status_code, 400)
        self.assertFalse(self.web_file("alerts.json").exists())

    def test_analysis_saves_alerts_without_duplicates_in_web_folder_only(self):
        self.assertIn("4 nouvelle(s) enregistrée(s), 4 au total", self.post("/analyse/lancer"))
        self.assertIn("0 nouvelle(s) enregistrée(s), 4 au total", self.post("/analyse/lancer"))
        self.assertTrue(self.web_file("alerts.json").is_file())
        self.assertFalse((self.folder / "out" / "alerts.json").exists())  # données de la CLI intactes

    def alert_id(self):
        self.post("/analyse/lancer")
        return re.search(r"/alertes/(R[12]-[0-9a-f]{16})/incident", self.get("/alertes")).group(1)

    def test_convert_alert_once_then_refuse_duplicate(self):
        alert_id = self.alert_id()
        self.assertIn("Incident INC-0001 créé", self.post(f"/alertes/{alert_id}/incident"))
        self.assertIn("a déjà l'incident INC-0001", self.post(f"/alertes/{alert_id}/incident"))
        data = json.loads(self.web_file("incidents.json").read_text(encoding="utf-8"))
        self.assertEqual(len(data["incidents"]), 1)

    def test_status_transitions_and_validation(self):
        self.post(f"/alertes/{self.alert_id()}/incident")
        self.assertIn("transition OPEN -> RESOLVED interdite", self.post("/incidents/INC-0001/statut", statut="RESOLVED"))
        self.assertIn("Commentaire trop long", self.post("/incidents/INC-0001/statut", statut="IN_PROGRESS",
                                                         commentaire="x" * 201))
        self.assertIn("Statut inconnu", self.post("/incidents/INC-0001/statut", statut="CLOSED"))
        html = self.post("/incidents/INC-0001/statut", statut="IN_PROGRESS", commentaire="IP bloquée")
        self.assertIn("statut IN_PROGRESS enregistré", html)
        self.assertIn("« IP bloquée »", self.get("/incidents/INC-0001"))  # relu depuis le fichier JSON

    def test_unknown_or_malformed_identifiers_give_404(self):
        self.get("/incidents/INC-0042", code=404)
        self.get("/incidents/abc", code=404)
        self.assertEqual(self.client.post("/alertes/R1-0000000000000000/incident",
                                          data={"csrf_token": TOKEN}).status_code, 404)

    def test_reports_generation_and_restricted_download(self):
        self.assertIn("3 rapports générés", self.post("/rapports/generer"))
        for name in ("supervision.csv", "alertes-incidents.json", "resume.txt"):
            self.assertTrue(self.web_file(name).is_file(), name)
        self.assertEqual(self.client.get("/rapports/resume.txt").status_code, 200)
        self.get("/rapports/config.web.json", code=404)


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


class SettingsTest(WebTestCase):
    FORM = {"r1_enabled": "on", "r1_threshold": "7", "r1_window": "10", "r1_severity": "HIGH",
            "r2_enabled": "on", "r2_threshold": "5", "r2_window": "10", "r2_severity": "CRITICAL"}

    def test_valid_settings_change_detection_without_touching_config_file(self):
        original = (self.folder / "config.web.json").read_text(encoding="utf-8")
        self.assertIn("Réglages enregistrés", self.post("/parametres", **self.FORM))
        self.assertTrue(self.web_file("parametres.json").is_file())
        self.assertEqual((self.folder / "config.web.json").read_text(encoding="utf-8"), original)
        # Seuil R1 = 7 : seule 203.0.113.45 a 6 échecs, aucune IP n'atteint 7 → plus d'alerte R1.
        self.assertIn("1 alerte(s) détectée(s)", self.post("/analyse/lancer"))

    def test_invalid_settings_are_refused_and_not_saved(self):
        for field, value in (("r1_threshold", "0"), ("r1_window", "abc"), ("r2_severity", "URGENT")):
            with self.subTest(field=field):
                html = self.post("/parametres", **{**self.FORM, field: value})
                self.assertTrue("Réglages refusés" in html or "nombres entiers" in html)
                self.assertFalse(self.web_file("parametres.json").exists())

    def test_corrupted_settings_file_gives_clear_error(self):
        self.web_file("parametres.json").parent.mkdir(parents=True)
        self.web_file("parametres.json").write_text("{", encoding="utf-8")
        self.assertIn("réglages web illisibles", self.get("/", code=400))


if __name__ == "__main__":
    unittest.main()
