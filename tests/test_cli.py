"""Tests du point d'entrée main.py (menu Phase 0).

Les tests appellent ``main.main()`` directement avec une fonction de saisie
simulée, ce qui évite toute interaction clavier. Un test lance aussi un vrai
sous-processus pour vérifier ``python main.py --version``.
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
        code = cli.main(argv, input_func=scripted_input(*answers))
    return code, out.getvalue(), err.getvalue()


class CliTest(unittest.TestCase):
    def test_menu_displays_and_quits(self):
        code, out, _ = run_main([], "0")
        self.assertEqual(code, cli.EXIT_OK)
        self.assertIn("ASSR SENTINEL", out)
        self.assertIn(f"v{__version__}", out)
        self.assertIn("1. Charger et valider l'inventaire", out)
        self.assertIn("0. Quitter", out)

    def test_invalid_choice_is_reported_and_menu_continues(self):
        code, out, _ = run_main([], "9", "abc", "0")
        self.assertEqual(code, cli.EXIT_OK)
        self.assertIn('Choix invalide : "9"', out)
        self.assertIn('Choix invalide : "abc"', out)

    def test_unimplemented_features_are_explicitly_flagged(self):
        code, out, _ = run_main([], "1", "2", "3", "4", "5", "0")
        self.assertEqual(code, cli.EXIT_OK)
        self.assertEqual(out.count("[NON IMPLÉMENTÉ]"), 5)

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

    def test_missing_config_gives_clear_error_and_nonzero_exit(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, out, err = run_main(["--config", str(Path(tmp) / "absent.json")], "0")
        self.assertEqual(code, cli.EXIT_CONFIG_ERROR)
        self.assertIn("Erreur de configuration", err)
        self.assertNotIn("ASSR SENTINEL", out)  # le menu ne doit pas s'afficher

    def test_invalid_json_config_gives_nonzero_exit(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "config.json"
            bad.write_text("{ pas du json", encoding="utf-8")
            code, _, err = run_main(["--config", str(bad)])
        self.assertEqual(code, cli.EXIT_CONFIG_ERROR)
        self.assertIn("JSON invalide", err)

    def test_version_flag_in_real_process(self):
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        proc = subprocess.run(
            [sys.executable, str(ROOT / "main.py"), "--version"],
            capture_output=True, text=True, encoding="utf-8", cwd=ROOT, env=env, timeout=60,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout.strip(), f"ASSR Sentinel {__version__}")


if __name__ == "__main__":
    unittest.main()
