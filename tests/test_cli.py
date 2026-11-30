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
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from tests._helpers import ROOT
import main as cli
from src import __version__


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

    def test_unimplemented_features_are_explicitly_flagged(self):
        code, out, _ = run_main([], "1", "2", "3", "4", "5", "0")
        self.assertEqual(code, cli.EXIT_OK)
        self.assertEqual(out.count("[NON IMPLÉMENTÉ]"), 5)
        self.assertEqual(out.count("Aucun traitement n'a été effectué."), 5)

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
    def test_each_command_reports_not_implemented_with_exit_3(self):
        for feature in cli.FEATURES:
            with self.subTest(command=feature.command):
                code, out, err = run_main([feature.command])
                self.assertEqual(code, cli.EXIT_NOT_IMPLEMENTED)
                self.assertIn("[NON IMPLÉMENTÉ]", err)
                self.assertNotIn("ASSR SENTINEL", out)  # pas de menu en mode commande

    def test_inventory_accepts_environment_filter(self):
        code, _, err = run_main(["inventory", "--environment", "production"])
        self.assertEqual(code, cli.EXIT_NOT_IMPLEMENTED)
        self.assertIn("inventaire", err)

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
        with tempfile.TemporaryDirectory() as tmp:
            proc = run_process(["inventory"], cwd=Path(tmp))
        self.assertEqual(proc.returncode, cli.EXIT_NOT_IMPLEMENTED, proc.stderr)
        self.assertIn("NON IMPL", proc.stderr.decode("utf-8"))

    def test_redirected_output_is_valid_utf8(self):
        """Non-régression ANO-P0-001 : accents corrects quand la sortie est redirigée.

        Avant correction, sous Windows, « Exécuter » était écrit en cp1252
        (octet 0xE9), ce qui n'est pas de l'UTF-8 valide.
        """
        proc = run_process([], stdin="2\n0\n")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        text = proc.stdout.decode("utf-8")  # lève UnicodeDecodeError si l'anomalie revient
        self.assertIn("2. Exécuter la supervision simulée", text)
        self.assertIn("[NON IMPLÉMENTÉ] Exécuter la supervision simulée", text)
        self.assertNotIn("\033[", text)  # jamais de couleurs ANSI dans une sortie redirigée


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
