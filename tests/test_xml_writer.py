"""Тесты сериализации значений в XML."""

from __future__ import annotations

import unittest
from xml.etree import ElementTree

from src.ast_nodes import Entry, Number, Reference, String, Table
from src.xml_writer import serialize


def parse_xml(document: str) -> ElementTree.Element:
    """Разбирает строку XML и возвращает корневой элемент."""
    return ElementTree.fromstring(document)


class XmlWriterTest(unittest.TestCase):
    """Проверяет структуру, экранирование и формат XML."""

    def test_number_document(self) -> None:
        """Число выводится в элементе number с XML-декларацией."""
        document = serialize(Number("+3.14"))
        self.assertTrue(document.startswith('<?xml version="1.0"'))
        self.assertTrue(document.endswith("\n"))
        root = parse_xml(document)
        self.assertEqual(root.tag, "configuration")
        self.assertEqual(root[0].tag, "number")
        self.assertEqual(root[0].text, "+3.14")

    def test_string_escaping(self) -> None:
        """Специальные символы строки экранируются в XML."""
        document = serialize(String("a < b & c"))
        self.assertIn("&lt;", document)
        self.assertIn("&amp;", document)
        root = parse_xml(document)
        self.assertEqual(root[0].tag, "string")
        self.assertEqual(root[0].text, "a < b & c")

    def test_empty_string(self) -> None:
        """Пустая строка остаётся корректным XML-элементом."""
        document = serialize(String(""))
        root = parse_xml(document)
        self.assertEqual(root[0].tag, "string")
        self.assertIsNone(root[0].text)

    def test_empty_table(self) -> None:
        """Пустой словарь превращается в пустой элемент table."""
        document = serialize(Table((), 1, 1))
        root = parse_xml(document)
        self.assertEqual(root[0].tag, "table")
        self.assertEqual(list(root[0]), [])

    def test_nested_table_structure(self) -> None:
        """Вложенные словари дают цепочку entry и table."""
        inner = Table((Entry("x", Number("1.5"), 1, 1),), 1, 1)
        outer = Table((Entry("point", inner, 1, 1),), 1, 1)
        root = parse_xml(serialize(outer))
        table = root[0]
        self.assertEqual(table.tag, "table")
        entry = table[0]
        self.assertEqual(entry.tag, "entry")
        self.assertEqual(entry.attrib["key"], "point")
        self.assertEqual(entry[0].tag, "table")
        self.assertEqual(entry[0][0].attrib["key"], "x")
        self.assertEqual(entry[0][0][0].text, "1.5")

    def test_entries_keep_order(self) -> None:
        """Порядок пар в словаре сохраняется в XML."""
        table = Table(
            (
                Entry("first", Number("1.0"), 1, 1),
                Entry("second", String("two"), 1, 1),
            ),
            1,
            1,
        )
        document = serialize(table)
        first = document.index('key="first"')
        second = document.index('key="second"')
        self.assertLess(first, second)

    def test_indentation(self) -> None:
        """Вложенные элементы имеют отступы по два пробела."""
        table = Table((Entry("a", Number("1.0"), 1, 1),), 1, 1)
        document = serialize(table)
        self.assertIn("\n  <table>", document)
        self.assertIn("\n    <entry", document)
        self.assertIn("\n      <number>", document)

    def test_unsupported_value(self) -> None:
        """Ссылка не должна попадать в XML-сериализатор."""
        with self.assertRaises(TypeError):
            serialize(Reference("x", 1, 1))


if __name__ == "__main__":
    unittest.main()
