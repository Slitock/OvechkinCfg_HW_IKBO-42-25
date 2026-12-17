"""Узлы синтаксического дерева конфигурационного языка."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Union


@dataclass(frozen=True)
class Number:
    """Числовой литерал в исходном написании."""

    text: str


@dataclass(frozen=True)
class String:
    """Строковый литерал без окружающих кавычек."""

    value: str


@dataclass(frozen=True)
class Reference:
    """Ссылка на константу вида ^{имя}."""

    name: str
    line: int
    column: int


@dataclass(frozen=True)
class Entry:
    """Пара ключ-значение внутри словаря."""

    key: str
    value: Value
    line: int
    column: int


@dataclass(frozen=True)
class Table:
    """Словарь table(...)."""

    entries: tuple[Entry, ...]
    line: int
    column: int


@dataclass(frozen=True)
class Declaration:
    """Объявление константы var имя = значение;."""

    name: str
    value: Value
    line: int
    column: int


@dataclass(frozen=True)
class Program:
    """Программа: объявления констант и итоговое значение."""

    declarations: tuple[Declaration, ...]
    result: Value


Value = Union[Number, String, Reference, Table]
ResolvedValue = Union[Number, String, Table]
