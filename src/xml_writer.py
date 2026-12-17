"""Сериализация вычисленного значения в XML."""

from __future__ import annotations

import xml.etree.ElementTree as ET

from src.ast_nodes import Number, ResolvedValue, String, Table

INDENT = "  "


def serialize(value: ResolvedValue) -> str:
    """Возвращает XML-документ для итогового значения."""
    root = ET.Element("configuration")
    root.append(to_element(value))
    ET.indent(root, space=INDENT)
    body = ET.tostring(root, encoding="unicode")
    return f'<?xml version="1.0" encoding="UTF-8"?>\n{body}\n'


def to_element(value: ResolvedValue) -> ET.Element:
    """Создаёт XML-элемент для значения."""
    if isinstance(value, Number):
        element = ET.Element("number")
        element.text = value.text
        return element
    if isinstance(value, String):
        element = ET.Element("string")
        element.text = value.value
        return element
    if isinstance(value, Table):
        element = ET.Element("table")
        for entry in value.entries:
            item = ET.SubElement(element, "entry", key=entry.key)
            item.append(to_element(entry.value))
        return element
    raise TypeError(f"unsupported value: {type(value).__name__}")
