"""Проверки stdin, stdout, stderr и YAML, создаваемого CLI."""

from pathlib import Path
import subprocess
import sys
import unittest

import yaml


_EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def run_cli(source):
    """Запускает модуль отдельным процессом и передаёт текст в stdin."""
    return subprocess.run(
        [sys.executable, "-m", "configlang"],
        input=source, capture_output=True, encoding="utf-8", timeout=10,
    )


class CliTests(unittest.TestCase):
    """Проверяет преобразование примеров и ошибки командной строки."""

    def read_yaml(self, source):
        """Проверяет успешный запуск и разбирает его YAML."""
        result = run_cli(source)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        return yaml.safe_load(result.stdout)

    def test_web_service_example(self):
        source = (_EXAMPLES / "web_service.cfg").read_text(encoding="utf-8")
        self.assertEqual(self.read_yaml(source), {
            "service": "catalog",
            "http": {
                "host": "127.0.0.1", "port": 8080,
                "health_check": {"path": "/health", "timeout_ms": 250},
            },
            "log": {"level": "info", "format": "json"},
        })

    def test_greenhouse_example(self):
        source = (_EXAMPLES / "greenhouse.cfg").read_text(encoding="utf-8")
        self.assertEqual(self.read_yaml(source), {
            "site": "Теплица 4",
            "temperature": {
                "day": {"target": 24, "unit": "celsius"},
                "night": {"minimum": -2, "unit": "celsius"},
            },
            "irrigation": {"interval_minutes": 45, "duration_seconds": 90},
        })

    def test_yaml_strings_retain_their_types(self):
        self.assertEqual(self.read_yaml("struct { yes = q(true), x = q(12) }"),
                         {"yes": "true", "x": "12"})
        self.assertEqual(self.read_yaml("q(42)"), "42")

    def test_repeated_dictionary_reference_is_expanded(self):
        source = "v := struct { n = 2 }; struct { a = $[v], b = $[v] }"
        result = run_cli(source)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "a:\n  n: 2\nb:\n  n: 2\n")

    def test_errors_use_stderr_and_leave_stdout_empty(self):
        cases = (
            ("struct { a = @ }", "строка 1, столбец 14: синтаксическая ошибка"),
            ("struct { a = $[x] }", "константа «x» не объявлена"),
        )
        for source, message in cases:
            with self.subTest(source=source):
                result = run_cli(source)
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, "")
                self.assertIn(message, result.stderr)
