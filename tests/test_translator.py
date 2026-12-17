"""Тесты трансляции констант и ссылок."""

from __future__ import annotations

import unittest

from src.ast_nodes import Entry, Number, String, Table
from src.errors import ConfigError
from src.parser import parse
from src.translator import translate


def resolve_source(source: str):
    """Разбирает и транслирует исходный текст."""
    return translate(parse(source))


class TranslatorTest(unittest.TestCase):
    """Проверяет вычисление констант и семантические ошибки."""

    def test_reference_to_number_and_string(self) -> None:
        """Ссылка на числовую и строковую константу даёт значение."""
        source = "var n = -2.5;\nvar s = 'abc';\ntable(n => ^{n}, s => ^{s})"
        value = resolve_source(source)
        self.assertIsInstance(value, Table)
        entries = {entry.key: entry.value for entry in value.entries}
        self.assertEqual(entries["n"], Number("-2.5"))
        self.assertEqual(entries["s"], String("abc"))

    def test_nested_tables_and_references(self) -> None:
        """Ссылки работают на любой глубине вложенности."""
        source = (
            "var host = 'db';\n"
            "var port = 5432.0;\n"
            "table(\n"
            "  db => table(\n"
            "    host => ^{host},\n"
            "    port => ^{port},\n"
            "    opts => table(ssl => 'on')\n"
            "  )\n"
            ")\n"
        )
        value = resolve_source(source)
        db = value.entries[0].value
        entries = {entry.key: entry.value for entry in db.entries}
        self.assertEqual(entries["host"], String("db"))
        self.assertEqual(entries["port"], Number("5432.0"))
        opts = entries["opts"]
        self.assertIsInstance(opts, Table)
        self.assertEqual(opts.entries[0].value, String("on"))

    def test_reference_to_table(self) -> None:
        """Константа может хранить словарь и подставляться целиком."""
        source = (
            "var defaults = table(retries => 3.0, timeout => 2.5);\n"
            "table(http => ^{defaults}, grpc => ^{defaults})\n"
        )
        value = resolve_source(source)
        self.assertEqual(len(value.entries), 2)
        first = value.entries[0].value
        second = value.entries[1].value
        self.assertIsInstance(first, Table)
        self.assertEqual(first, second)
        self.assertEqual(first.entries[0].key, "retries")

    def test_declaration_uses_previous_constant(self) -> None:
        """Объявление может ссылаться на уже объявленную константу."""
        source = "var base = 10.0;\nvar copy = ^{base};\n^{copy}"
        self.assertEqual(resolve_source(source), Number("10.0"))

    def test_empty_table_is_resolved(self) -> None:
        """Пустой словарь остаётся пустым словарём."""
        value = resolve_source("table()")
        self.assertEqual(value, Table((), 1, 1))

    def test_undefined_constant(self) -> None:
        """Ссылка на необъявленную константу — семантическая ошибка."""
        with self.assertRaises(ConfigError) as caught:
            resolve_source("table(a => ^{missing})")
        message = caught.exception.format()
        self.assertIn("undefined constant 'missing'", message)
        self.assertIn("line 1, column 14", message)

    def test_forward_reference_is_undefined(self) -> None:
        """Ссылаться можно только на объявленную выше константу."""
        source = "var first = ^{second};\nvar second = 1.5;\n^{first}"
        with self.assertRaises(ConfigError) as caught:
            resolve_source(source)
        self.assertIn("undefined constant 'second'", caught.exception.format())

    def test_duplicate_constant(self) -> None:
        """Повторное объявление константы запрещено."""
        source = "var x = 1.5;\nvar x = 2.5;\n^{x}"
        with self.assertRaises(ConfigError) as caught:
            resolve_source(source)
        message = caught.exception.format()
        self.assertIn("constant 'x' is already defined", message)
        self.assertIn("line 2, column 5", message)

    def test_duplicate_key_in_table(self) -> None:
        """Повторяющийся ключ в одном словаре запрещён."""
        with self.assertRaises(ConfigError) as caught:
            resolve_source("table(a => 1.5, a => 2.5)")
        message = caught.exception.format()
        self.assertIn("duplicate key 'a' in table", message)
        self.assertIn("line 1, column 17", message)

    def test_duplicate_key_in_nested_table(self) -> None:
        """Повтор ключа проверяется и во вложенных словарях."""
        source = "table(outer => table(k => 1.5, k => 2.5))"
        with self.assertRaises(ConfigError) as caught:
            resolve_source(source)
        self.assertIn("duplicate key 'k'", caught.exception.format())

    def test_duplicate_key_in_declared_table(self) -> None:
        """Ошибка в таблице-константе видна даже без её использования."""
        source = "var bad = table(k => 1.5, k => 2.5);\n1.5"
        with self.assertRaises(ConfigError) as caught:
            resolve_source(source)
        self.assertIn("duplicate key 'k'", caught.exception.format())

    def test_error_inside_declaration(self) -> None:
        """Ошибка внутри значения константы содержит её позицию."""
        source = "var x = table(a => ^{ghost});\n^{x}"
        with self.assertRaises(ConfigError) as caught:
            resolve_source(source)
        message = caught.exception.format()
        self.assertIn("undefined constant 'ghost'", message)
        self.assertIn("line 1, column 22", message)


if __name__ == "__main__":
    unittest.main()
