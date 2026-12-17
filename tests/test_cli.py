"""Интеграционные тесты командной строки."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tests.support import ROOT, run_cli

VALID_SOURCE = "var x = 1.5;\ntable(a => ^{x})\n"


class CliTest(unittest.TestCase):
    """Проверяет аргументы, потоки ввода-вывода и коды возврата."""

    def test_success_with_short_output_flag(self) -> None:
        """Успешный запуск пишет XML в файл из -o."""
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "out.xml"
            result = run_cli(["-o", str(output)], VALID_SOURCE)
            self.assertEqual(result.returncode, 0)
            self.assertEqual(result.stdout, "")
            self.assertEqual(result.stderr, "")
            document = output.read_text(encoding="utf-8")
            self.assertIn('<entry key="a">', document)
            self.assertIn("<number>1.5</number>", document)

    def test_success_with_long_output_flag(self) -> None:
        """Длинная форма --output работает так же, как -o."""
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "out.xml"
            result = run_cli(["--output", str(output)], "42.5")
            self.assertEqual(result.returncode, 0)
            self.assertIn("<number>42.5</number>", output.read_text("utf-8"))

    def test_run_script(self) -> None:
        """Скрипт run.sh запускает транслятор из корня проекта."""
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "out.xml"
            command = [str(ROOT / "run.sh")]
            result = run_cli(["-o", str(output)], "42.5", command)
            self.assertEqual(result.returncode, 0)
            self.assertTrue(output.exists())

    def test_missing_output_option(self) -> None:
        """Без -o программа сообщает об ошибке использования."""
        result = run_cli([], "1.5")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("missing required option", result.stderr)
        self.assertIn("usage:", result.stderr)

    def test_unknown_option(self) -> None:
        """Неизвестный ключ отклоняется с кодом 2."""
        result = run_cli(["--unknown", "x"], "1.5")
        self.assertEqual(result.returncode, 2)
        self.assertIn("unknown option: --unknown", result.stderr)

    def test_missing_option_value(self) -> None:
        """Ключ без значения отклоняется с кодом 2."""
        result = run_cli(["-o"], "1.5")
        self.assertEqual(result.returncode, 2)
        self.assertIn("missing value for -o", result.stderr)

    def test_duplicate_output_option(self) -> None:
        """Повторный -o отклоняется, файлы не создаются."""
        with tempfile.TemporaryDirectory() as folder:
            first = Path(folder) / "a.xml"
            second = Path(folder) / "b.xml"
            arguments = ["-o", str(first), "-o", str(second)]
            result = run_cli(arguments, "1.5")
            self.assertEqual(result.returncode, 2)
            self.assertIn("given twice", result.stderr)
            self.assertFalse(first.exists())
            self.assertFalse(second.exists())

    def test_syntax_error(self) -> None:
        """Синтаксическая ошибка печатается в stderr, файл не создаётся."""
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "out.xml"
            result = run_cli(["-o", str(output)], "table(a => )")
            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stdout, "")
            self.assertIn("error: line 1, column", result.stderr)
            self.assertIn("unexpected token", result.stderr)
            self.assertFalse(output.exists())

    def test_semantic_error(self) -> None:
        """Ссылка на неизвестную константу даёт код 1."""
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "out.xml"
            result = run_cli(["-o", str(output)], "^{ghost}")
            self.assertEqual(result.returncode, 1)
            self.assertIn("undefined constant 'ghost'", result.stderr)
            self.assertFalse(output.exists())

    def test_unwritable_output(self) -> None:
        """Ошибка записи файла даёт код 1 и сообщение."""
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "missing" / "out.xml"
            result = run_cli(["-o", str(output)], "1.5")
            self.assertEqual(result.returncode, 1)
            self.assertIn("cannot write output", result.stderr)

    def test_empty_input(self) -> None:
        """Пустой ввод — ошибка разбора, а не пустой XML."""
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "out.xml"
            result = run_cli(["-o", str(output)], "")
            self.assertEqual(result.returncode, 1)
            self.assertIn("unexpected end of input", result.stderr)
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
