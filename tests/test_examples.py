"""Проверка примеров конфигураций из разных предметных областей."""

from __future__ import annotations

import unittest
from xml.etree import ElementTree
from pathlib import Path

from src.parser import parse
from src.translator import translate
from src.xml_writer import serialize

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


class ExamplesTest(unittest.TestCase):
    """Сверяет результат транслятора с эталонными XML-файлами."""

    def check_example(self, name: str) -> None:
        """Транслирует .cfg и сравнивает с .xml."""
        source = (EXAMPLES / f"{name}.cfg").read_text("utf-8")
        expected = (EXAMPLES / f"{name}.xml").read_text("utf-8")
        document = serialize(translate(parse(source)))
        self.assertEqual(document, expected)
        root = ElementTree.fromstring(document)
        self.assertEqual(root.tag, "configuration")

    def test_web_service_example(self) -> None:
        """Пример веб-сервиса транслируется без расхождений."""
        self.check_example("web_service")

    def test_robot_cell_example(self) -> None:
        """Пример роботизированной ячейки транслируется без расхождений."""
        self.check_example("robot_cell")

    def test_examples_use_different_domains(self) -> None:
        """Примеры описывают разные предметные области."""
        web = (EXAMPLES / "web_service.cfg").read_text("utf-8")
        robot = (EXAMPLES / "robot_cell.cfg").read_text("utf-8")
        self.assertIn("database", web)
        self.assertIn("conveyor", robot)

    def test_examples_cover_nesting_and_constants(self) -> None:
        """Примеры содержат вложенность, комментарии и константы."""
        for name in ("web_service", "robot_cell"):
            source = (EXAMPLES / f"{name}.cfg").read_text("utf-8")
            self.assertIn("--[[", source)
            self.assertIn("^{", source)
            self.assertIn("table(", source)


if __name__ == "__main__":
    unittest.main()
