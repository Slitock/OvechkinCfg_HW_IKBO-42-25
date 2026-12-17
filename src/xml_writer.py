"""Сериализация вычисленного значения в XML."""

from __future__ import annotations

from xml.etree import ElementTree

from src.ast_nodes import Number, ResolvedValue, String, Table

INDENT = "  "


def serialize(value: ResolvedValue) -> str:
    """Возвращает XML-документ для итогового значения."""
    root = ElementTree.Element("configuration")
    root.append(to_element(value))
    ElementTree.indent(root, space=INDENT)
    body = ElementTree.tostring(root, encoding="unicode")
    return f'<?xml version="1.0" encoding="UTF-8"?>\n{body}\n'


def to_element(value: ResolvedValue) -> ElementTree.Element:
    """Создаёт XML-элемент для значения."""
    if isinstance(value, Number):
        element = ElementTree.Element("number")
        element.text = value.text
        return element
    if isinstance(value, String):
        element = ElementTree.Element("string")
        element.text = value.value
        return element
    if isinstance(value, Table):
        element = ElementTree.Element("table")
        for entry in value.entries:
            item = ElementTree.SubElement(element, "entry", key=entry.key)
            item.append(to_element(entry.value))
        return element
    raise TypeError(f"unsupported value: {type(value).__name__}")
