"""Тесты синтаксического анализатора."""

from __future__ import annotations

import unittest

from src.ast_nodes import (
    Declaration,
    Entry,
    Number,
    Program,
    Reference,
    String,
    Table,
)
from src.errors import ConfigError
from src.parser import parse


class ParserTest(unittest.TestCase):
    """Проверяет построение дерева и синтаксические ошибки."""

    def test_number_and_string_results(self) -> None:
        """Итоговым значением может быть число или строка."""
        self.assertEqual(parse("42.5"), Program((), Number("42.5")))
        self.assertEqual(parse("'text'"), Program((), String("text")))

    def test_empty_table(self) -> None:
        """Пустой словарь table() допустим."""
        program = parse("table()")
        self.assertEqual(program.declarations, ())
        self.assertEqual(program.result, Table((), 1, 1))

    def test_nested_table(self) -> None:
        """Вложенные словари сохраняют структуру и позиции."""
        program = parse("table(a => table(b => 1.5))")
        table = program.result
        self.assertIsInstance(table, Table)
        self.assertEqual(len(table.entries), 1)
        outer = table.entries[0]
        self.assertEqual(outer.key, "a")
        inner = outer.value
        self.assertIsInstance(inner, Table)
        self.assertEqual(inner.entries[0].key, "b")
        self.assertEqual(inner.entries[0].value, Number("1.5"))

    def test_declarations_and_reference(self) -> None:
        """Объявления и ссылки попадают в дерево с позициями."""
        source = "var port = 8080.0;\nvar host = 'local';\n^{port}"
        program = parse(source)
        self.assertEqual(len(program.declarations), 2)
        first = program.declarations[0]
        self.assertEqual(first.name, "port")
        self.assertEqual(first.value, Number("8080.0"))
        self.assertEqual(first.line, 1)
        self.assertEqual(program.declarations[1].value, String("local"))
        self.assertEqual(program.result, Reference("port", 3, 3))

    def test_comments_inside_expression(self) -> None:
        """Комментарии могут стоять между любыми токенами."""
        source = (
            '" header\n'
            "table(\n"
            "  --[[ key => value ]]\n"
            "  key => 'value' \" tail\n"
            ")\n"
        )
        program = parse(source)
        self.assertIsInstance(program.result, Table)
        entry = program.result.entries[0]
        self.assertEqual(entry.key, "key")
        self.assertEqual(entry.value, String("value"))

    def test_missing_semicolon(self) -> None:
        """Пропущенная точка с запятой — синтаксическая ошибка."""
        with self.assertRaises(ConfigError) as caught:
            parse("var x = 1.5\n^{x}")
        message = caught.exception.format()
        self.assertIn("line 2, column 1", message)
        self.assertIn("unexpected token '^{'", message)

    def test_missing_comma_between_entries(self) -> None:
        """Запятая между парами словаря обязательна."""
        source = "table(\n  a => 1.5\n  b => 2.5\n)"
        with self.assertRaises(ConfigError) as caught:
            parse(source)
        message = caught.exception.format()
        self.assertIn("line 3, column 3", message)
        self.assertIn("unexpected token 'b'", message)

    def test_trailing_comma_is_rejected(self) -> None:
        """Запятая перед закрывающей скобкой не допускается."""
        with self.assertRaises(ConfigError) as caught:
            parse("table(a => 1.5,)")
        self.assertIn("unexpected token ')'", caught.exception.format())

    def test_wrong_arrow(self) -> None:
        """В паре словаря нужен ровно =>, а не =."""
        with self.assertRaises(ConfigError) as caught:
            parse("table(a = 1.5)")
        self.assertIn("unexpected token '='", caught.exception.format())

    def test_missing_closing_brace_in_reference(self) -> None:
        """Ссылка ^{имя} должна закрываться скобкой."""
        with self.assertRaises(ConfigError) as caught:
            parse("^{name")
        self.assertIn("unexpected end of input", caught.exception.format())

    def test_missing_result_after_declarations(self) -> None:
        """Одних объявлений недостаточно, нужно итоговое значение."""
        with self.assertRaises(ConfigError) as caught:
            parse("var x = 1.5;")
        message = caught.exception.format()
        self.assertIn("unexpected end of input", message)
        self.assertIn("line 1", message)

    def test_extra_value_after_result(self) -> None:
        """После итогового значения не должно быть лишних токенов."""
        with self.assertRaises(ConfigError) as caught:
            parse("1.5 2.5")
        self.assertIn("unexpected token '2.5'", caught.exception.format())

    def test_empty_program(self) -> None:
        """Пустой ввод отклоняется как незавершённая программа."""
        with self.assertRaises(ConfigError) as caught:
            parse("")
        self.assertIn("unexpected end of input", caught.exception.format())


if __name__ == "__main__":
    unittest.main()
