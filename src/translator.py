"""Трансляция: вычисление констант и подстановка ссылок."""

from __future__ import annotations

from src.ast_nodes import (
    Declaration,
    Entry,
    Program,
    Reference,
    ResolvedValue,
    Table,
    Value,
)
from src.errors import ConfigError

Environment = dict[str, ResolvedValue]


def translate(program: Program) -> ResolvedValue:
    """Вычисляет константы и возвращает итоговое значение."""
    environment: Environment = {}
    for declaration in program.declarations:
        declare(declaration, environment)
    return resolve(program.result, environment)


def declare(declaration: Declaration, environment: Environment) -> None:
    """Добавляет константу в окружение."""
    if declaration.name in environment:
        raise ConfigError(
            f"constant {declaration.name!r} is already defined",
            declaration.line,
            declaration.column,
        )
    environment[declaration.name] = resolve(
        declaration.value,
        environment,
    )


def resolve(value: Value, environment: Environment) -> ResolvedValue:
    """Подставляет значения констант вместо ссылок."""
    if isinstance(value, Reference):
        return lookup(value, environment)
    if isinstance(value, Table):
        return resolve_table(value, environment)
    return value


def lookup(reference: Reference, environment: Environment) -> ResolvedValue:
    """Возвращает значение константы по ссылке."""
    if reference.name not in environment:
        raise ConfigError(
            f"undefined constant {reference.name!r}",
            reference.line,
            reference.column,
        )
    return environment[reference.name]


def resolve_table(table: Table, environment: Environment) -> Table:
    """Разрешает ссылки во всех значениях словаря."""
    entries: list[Entry] = []
    seen: set[str] = set()
    for entry in table.entries:
        check_unique_key(entry, seen)
        resolved = resolve(entry.value, environment)
        entries.append(Entry(entry.key, resolved, entry.line, entry.column))
    return Table(tuple(entries), table.line, table.column)


def check_unique_key(entry: Entry, seen: set[str]) -> None:
    """Запрещает повторяющиеся ключи в одном словаре."""
    if entry.key in seen:
        raise ConfigError(
            f"duplicate key {entry.key!r} in table",
            entry.line,
            entry.column,
        )
    seen.add(entry.key)
