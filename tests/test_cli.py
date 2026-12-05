"""Tests du point d'entrée main.py : menu interactif, commandes, codes de sortie
et non-régression de l'anomalie ANO-P0-001 (encodage UTF-8 de la sortie).

La plupart des tests appellent ``main.main()`` directement avec une fonction de
saisie simulée (aucune interaction clavier). Quelques tests lancent un vrai
processus Python pour vérifier le comportement réel (sortie redirigée,
répertoire courant différent).
"""

from __future__ import annotations

import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from tests._helpers import ROOT, make_project
import main as cli
from src import __version__
from src.exceptions import InventoryError


def scripted_input(*answers: str):
    """Fonction de saisie qui renvoie les réponses prévues, puis EOF."""
    queue = list(answers)

    def fake_input(prompt: str = "") -> str:
        if not queue:
            raise EOFError
        return queue.pop(0)

    return fake_input


def run_main(argv: list[str], *answers: str) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        try:
            code = cli.main(argv, input_func=scripted_input(*answers))
        except SystemExit as exc:  # argparse (--help, --version, arguments invalides)
            code = exc.code
    return code, out.getvalue(), err.getvalue()


def run_process(args: list[str], stdin: str = "", cwd: Path = ROOT) -> subprocess.CompletedProcess:
    """Lance ``python main.py ...`` dans un vrai processus ; la sortie est capturée en OCTETS.

    Les variables qui forceraient l'UTF-8 sont retirées pour reproduire les
    conditions réelles d'un utilisateur Windows (encodage local cp1252).
    """
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONIOENCODING", "PYTHONUTF8")}
    return subprocess.run(
        [sys.executable, str(ROOT / "main.py"), *args],
        input=stdin.encode("ascii"), capture_output=True, cwd=cwd, env=env, timeout=60,
    )


class MenuTest(unittest.TestCase):
    def test_menu_displays_and_quits(self):
        code, out, _ = run_main([], "0")
        self.assertEqual(code, cli.EXIT_OK)
        self.assertIn("ASSR SENTINEL", out)
        self.assertIn(f"v{__version__}", out)
        self.assertIn("1. Charger et valider l'inventaire", out)
        self.assertIn("0. Quitter", out)

    def test_invalid_choice_is_reported_and_menu_continues(self):
        code, out, _ = run_main([], "9", "abc", "", "0")
        self.assertEqual(code, cli.EXIT_OK)
        self.assertIn('Choix invalide : "9"', out)
        self.assertIn('Choix invalide : "abc"', out)
        self.assertIn('Choix invalide : ""', out)

    def test_business_error_in_menu_is_reported_and_menu_continues(self):
        def failing(config, options, out):
            raise InventoryError("fichier d'inventaire introuvable : x.json")

        with mock.patch.dict(cli.HANDLERS, {"inventory": failing}):
            code, out, _ = run_main([], "1", "0")
        self.assertEqual(code, cli.EXIT_OK)
        self.assertIn("Erreur : fichier d'inventaire introuvable", out)
        self.assertIn("Au revoir.", out)

    def test_end_of_input_exits_cleanly(self):
        code, out, _ = run_main([])  # aucune réponse : EOF immédiat
        self.assertEqual(code, cli.EXIT_OK)
        self.assertIn("Fin de l'entrée standard", out)

    def test_keyboard_interrupt_exits_with_130(self):
        def interrupted(prompt: str = "") -> str:
            raise KeyboardInterrupt

        out = io.StringIO()
        with redirect_stdout(out):
            code = cli.main([], input_func=interrupted)
        self.assertEqual(code, cli.EXIT_INTERRUPTED)
        self.assertIn("Interruption clavier", out.getvalue())


class ConfigErrorsTest(unittest.TestCase):
    def test_missing_config_gives_clear_error_and_exit_1(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, out, err = run_main(["--config", str(Path(tmp) / "absent.json")], "0")
        self.assertEqual(code, cli.EXIT_ERROR)
        self.assertIn("Erreur de configuration", err)
        self.assertNotIn("ASSR SENTINEL", out)  # le menu ne doit pas s'afficher

    def test_invalid_json_config_gives_exit_1(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "config.json"
            bad.write_text("{ pas du json", encoding="utf-8")
            code, _, err = run_main(["--config", str(bad)])
        self.assertEqual(code, cli.EXIT_ERROR)
        self.assertIn("JSON invalide", err)

    def test_missing_config_in_command_mode_gives_exit_1(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, _, err = run_main(["--config", str(Path(tmp) / "absent.json"), "inventory"])
        self.assertEqual(code, cli.EXIT_ERROR)
        self.assertIn("introuvable", err)


class CommandModeTest(unittest.TestCase):
    def test_command_without_handler_reports_not_implemented_with_exit_3(self):
        """Toutes les commandes sont implémentées en v1.0.0 : on retire temporairement un
        traitement pour vérifier le mécanisme « NON IMPLÉMENTÉ » (code 3), sans faux résultat."""
        handlers = {k: v for k, v in cli.HANDLERS.items() if k != "report"}
        with mock.patch.dict(cli.HANDLERS, handlers, clear=True):
            code, out, err = run_main(["report"])
            menu_code, menu_out, _ = run_main([], "5", "0")
        self.assertEqual(code, cli.EXIT_NOT_IMPLEMENTED)
        self.assertIn("[NON IMPLÉMENTÉ]", err)
        self.assertNotIn("ASSR SENTINEL", out)  # pas de menu en mode commande
        self.assertEqual(menu_code, cli.EXIT_OK)
        self.assertIn("Aucun traitement n'a été effectué.", menu_out)

    def test_inventory_accepts_environment_filter(self):
        args = cli.build_parser().parse_args(["inventory", "--environment", "production"])
        self.assertEqual(args.command, "inventory")
        self.assertEqual(cli._environment(args).value, "production")

    def test_registered_handler_receives_options_and_its_code_is_returned(self):
        received = {}

        def handler(config, options, out):
            received["environment"] = options.environment
            print("traitement réel", file=out)
            return cli.EXIT_OK

        with mock.patch.dict(cli.HANDLERS, {"inventory": handler}):
            code, out, _ = run_main(["--no-color", "inventory", "--environment", "test"])
        self.assertEqual(code, cli.EXIT_OK)
        self.assertEqual(received["environment"].value, "test")
        self.assertIn("traitement réel", out)

    def test_business_error_in_command_mode_gives_exit_1(self):
        def failing(config, options, out):
            raise InventoryError("JSON invalide dans inventory.json")

        with mock.patch.dict(cli.HANDLERS, {"inventory": failing}):
            code, _, err = run_main(["inventory"])
        self.assertEqual(code, cli.EXIT_ERROR)
        self.assertIn("Erreur : JSON invalide", err)

    def test_unexpected_error_in_command_mode_does_not_crash(self):
        """Non-régression ANO-P0-005 : pas de trace Python brute en mode commande."""
        def buggy(config, options, out):
            return 1 / 0

        with mock.patch.dict(cli.HANDLERS, {"analyze": buggy}):
            code, _, err = run_main(["analyze"])
        self.assertEqual(code, cli.EXIT_ERROR)
        self.assertIn("Erreur inattendue (ZeroDivisionError)", err)
        self.assertNotIn("Traceback", err)

    def test_keyboard_interrupt_in_command_mode_gives_130(self):
        def interrupted(config, options, out):
            raise KeyboardInterrupt

        with mock.patch.dict(cli.HANDLERS, {"report": interrupted}):
            code, _, _ = run_main(["report"])
        self.assertEqual(code, cli.EXIT_INTERRUPTED)

    def test_invalid_environment_is_an_argument_error(self):
        code, _, err = run_main(["inventory", "--environment", "staging"])
        self.assertEqual(code, cli.EXIT_USAGE)
        self.assertIn("invalid choice", err)

    def test_unknown_command_is_an_argument_error(self):
        code, _, _ = run_main(["scan"])
        self.assertEqual(code, cli.EXIT_USAGE)

    def test_help_lists_commands(self):
        code, out, _ = run_main(["--help"])
        self.assertEqual(code, 0)
        for feature in cli.FEATURES:
            self.assertIn(feature.command, out)

    def test_menu_and_commands_share_the_same_catalogue(self):
        self.assertEqual([f.menu_key for f in cli.FEATURES], ["1", "2", "3", "4", "5"])
        self.assertEqual(
            [f.command for f in cli.FEATURES], ["inventory", "supervision", "analyze", "incidents", "report"]
        )


class RealProcessTest(unittest.TestCase):
    def test_version_flag(self):
        proc = run_process(["--version"])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout.decode("utf-8").strip(), f"ASSR Sentinel {__version__}")

    def test_works_from_another_working_directory(self):
        """La configuration par défaut est trouvée même si l'on lance depuis un autre dossier."""
        with tempfile.TemporaryDirectory() as tmp:
            proc = run_process([], stdin="0\n", cwd=Path(tmp))
        self.assertEqual(proc.returncode, cli.EXIT_OK, proc.stderr)
        self.assertIn("ASSR SENTINEL", proc.stdout.decode("utf-8"))

    def test_redirected_output_is_valid_utf8(self):
        """Non-régression ANO-P0-001 : accents corrects quand la sortie est redirigée.

        Avant correction, sous Windows, « Exécuter » était écrit en cp1252
        (octet 0xE9), ce qui n'est pas de l'UTF-8 valide.
        """
        proc = run_process([], stdin="9\n0\n")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        text = proc.stdout.decode("utf-8")  # lève UnicodeDecodeError si l'anomalie revient
        self.assertIn("2. Exécuter la supervision simulée", text)
        self.assertIn("4. Consulter et gérer les incidents", text)
        self.assertNotIn("\033[", text)  # jamais de couleurs ANSI dans une sortie redirigée


class EndToEndTest(unittest.TestCase):
    """Parcours complets via main.py, dans une copie temporaire du projet (jamais dans out/ du dépôt)."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.folder = Path(self._tmp.name)
        self.config = str(make_project(self.folder))

    def tearDown(self):
        self._tmp.cleanup()

    def cmd(self, *args, answers=()):
        return run_main(["--no-color", "--config", self.config, *args], *answers)

    def test_inventory_command(self):
        code, out, _ = self.cmd("inventory", "--environment", "test")
        self.assertEqual(code, cli.EXIT_OK)
        self.assertIn("srv-test-01", out)
        self.assertNotIn("srv-web-01  ", out)
        self.assertIn("Anomalies : 6 au total", out)

    def test_repeated_analysis_creates_no_duplicate(self):
        _, first, _ = self.cmd("analyze")
        _, second, _ = self.cmd("analyze")
        self.assertIn("nouvelles alertes enregistrées : 4", first)
        self.assertIn("nouvelles alertes enregistrées : 0 — total enregistré : 4", second)

    def test_incident_workflow_survives_restart(self):
        self.cmd("analyze")
        self.assertEqual(self.cmd("incidents", "--convert", "1")[0], cli.EXIT_OK)
        self.assertEqual(self.cmd("incidents", "--status", "1", "RESOLVED")[0], cli.EXIT_ERROR)  # saut interdit
        self.assertEqual(self.cmd("incidents", "--status", "1", "IN_PROGRESS", "--comment", "en cours")[0], cli.EXIT_OK)
        code, out, _ = self.cmd("incidents", "--show", "INC-0001")  # nouvelle exécution = redémarrage
        self.assertEqual(code, cli.EXIT_OK)
        self.assertIn("OPEN -> IN_PROGRESS", out)
        self.assertIn("en cours", out)

    def test_unknown_incident_gives_exit_1(self):
        code, _, err = self.cmd("incidents", "--show", "INC-0042")
        self.assertEqual(code, cli.EXIT_ERROR)
        self.assertIn("incident inconnu", err)

    def test_unicode_digit_reference_gives_clear_error(self):
        """ANO-AUDIT-002 : « ² » passe isdigit() mais int() le refuse ; erreur claire, code 1."""
        self.cmd("analyze")
        for args in (("--convert", "²"), ("--show", "²"), ("--status", "²", "IN_PROGRESS")):
            with self.subTest(args=args):
                code, _, err = self.cmd("incidents", *args)
                self.assertEqual(code, cli.EXIT_ERROR)
                self.assertNotIn("inattendue", err)
                self.assertRegex(err, "(alerte|incident) inconnue? : ²")

    def test_malformed_incident_id_gives_clear_error_and_keeps_file(self):
        """ANO-AUDIT-003 : identifiant « INC-ABC » dans incidents.json."""
        self.cmd("analyze")
        self.cmd("incidents", "--convert", "1")
        path = self.folder / "out" / "incidents.json"
        path.write_text(path.read_text(encoding="utf-8").replace("INC-0001", "INC-ABC"), encoding="utf-8")
        avant = path.read_bytes()
        for args in (("--convert", "2"), ("--show", "INC-ABC"), ()):
            with self.subTest(args=args):
                code, _, err = self.cmd("incidents", *args)
                self.assertEqual(code, cli.EXIT_ERROR)
                self.assertNotIn("inattendue", err)
                self.assertIn("identifiant d'incident invalide", err)
        self.assertEqual(path.read_bytes(), avant)  # rien n'est supprimé ni écrasé

    def test_report_creates_three_files(self):
        self.cmd("analyze")
        code, out, _ = self.cmd("report")
        self.assertEqual(code, cli.EXIT_OK)
        for name in ("supervision.csv", "alertes-incidents.json", "resume.txt"):
            self.assertTrue((self.folder / "out" / name).is_file(), name)
        self.assertIn("198.51.100.23 : R1, R2", out)

    def test_missing_inventory_gives_exit_1(self):
        (self.folder / "data" / "inventory.json").unlink()
        code, _, err = self.cmd("inventory")
        self.assertEqual(code, cli.EXIT_ERROR)
        self.assertIn("introuvable", err)

    def test_empty_log_gives_no_alert(self):
        (self.folder / "data" / "ssh.log").write_text("", encoding="utf-8")
        code, out, _ = self.cmd("analyze")
        self.assertEqual(code, cli.EXIT_OK)
        self.assertIn("Alertes détectées dans cette analyse : 0", out)

    def test_interactive_incident_menu_handles_bad_input(self):
        self.cmd("analyze")
        answers = ["4", "2", "99", "2", "1", "3", "abc", "4", "1", "RESOLVED", "", "7", "0", "0"]
        code, out, _ = self.cmd(answers=answers)
        self.assertEqual(code, cli.EXIT_OK)
        self.assertIn("Erreur : alerte inconnue : 99", out)
        self.assertIn("Incident INC-0001 créé", out)
        self.assertIn("Erreur : incident inconnu : abc", out)
        self.assertIn("transition OPEN -> RESOLVED interdite", out)
        self.assertIn('Choix invalide : "7"', out)


class UnseenDataTest(unittest.TestCase):
    """T31 : jeu de données inédit (donnees_inedites/), autres seuils, sans modifier le code."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        shutil.copytree(ROOT / "donnees_inedites", Path(self._tmp.name) / "donnees_inedites")
        self.config = str(Path(self._tmp.name) / "donnees_inedites" / "config.json")

    def tearDown(self):
        self._tmp.cleanup()

    def test_expected_results(self):
        code, out, _ = run_main(["--no-color", "--config", self.config, "inventory"])
        self.assertEqual(code, cli.EXIT_OK)
        self.assertIn("Machines valides      : 4", out)
        code, out, _ = run_main(["--no-color", "--config", self.config, "supervision"])
        self.assertIn("Disponibilité      : 43%", out)
        code, out, _ = run_main(["--no-color", "--config", self.config, "analyze"])
        self.assertIn("Lignes non reconnues             : 4", out)
        self.assertIn("Alertes détectées dans cette analyse : 2", out)
        self.assertIn("203.0.113.10", out)
        self.assertIn("admin", out)


class OutputEncodingTest(unittest.TestCase):
    def test_reconfigures_a_cp1252_stream_to_utf8(self):
        raw = io.BytesIO()
        stream = io.TextIOWrapper(raw, encoding="cp1252")
        cli.configure_output_encoding([stream])
        stream.write("é")
        stream.flush()
        self.assertEqual(raw.getvalue(), "é".encode("utf-8"))

    def test_stream_without_reconfigure_is_left_untouched(self):
        stream = io.StringIO()  # n'a pas de méthode reconfigure()
        cli.configure_output_encoding([stream])
        stream.write("é")
        self.assertEqual(stream.getvalue(), "é")

    def test_stream_refusing_reconfigure_does_not_crash(self):
        class Refusing:
            def reconfigure(self, **kwargs):
                raise io.UnsupportedOperation("non modifiable")

        cli.configure_output_encoding([Refusing()])  # ne doit lever aucune exception


if __name__ == "__main__":
    unittest.main()
