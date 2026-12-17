"""Командная строка транслятора конфигурационного языка в XML."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Sequence

from src.errors import ConfigError
from src.parser import parse
from src.translator import translate
from src.xml_writer import serialize

EXIT_OK = 0
EXIT_FAILURE = 1
EXIT_USAGE = 2
OUTPUT_FLAGS = ("-o", "--output")
PAIR = 2
USAGE = "usage: run.sh -o <output.xml> < input.cfg"


class UsageError(Exception):
    """Ошибка параметров командной строки."""


def read_output_path(arguments: Sequence[str]) -> str:
    """Читает путь к выходному XML из ключа -o/--output."""
    output = None
    index = 0
    while index < len(arguments):
        flag = arguments[index]
        value_index = index + 1
        if flag not in OUTPUT_FLAGS:
            raise UsageError(f"unknown option: {flag}")
        if value_index >= len(arguments):
            raise UsageError(f"missing value for {flag}")
        if output is not None:
            raise UsageError(f"option {flag} given twice")
        output = arguments[value_index]
        index += PAIR
    if output is None or not output.strip():
        raise UsageError("missing required option: -o/--output")
    return output


def write_output(path: str, text: str) -> None:
    """Записывает XML в файл в кодировке UTF-8."""
    Path(path).write_text(text, encoding="utf-8")


def run(arguments: Sequence[str]) -> int:
    """Выполняет преобразование и возвращает код выхода."""
    try:
        output_path = read_output_path(arguments)
    except UsageError as error:
        print(f"error: {error}", file=sys.stderr)
        print(USAGE, file=sys.stderr)
        return EXIT_USAGE
    source = sys.stdin.read()
    try:
        program = parse(source)
        value = translate(program)
        document = serialize(value)
    except ConfigError as error:
        print(f"error: {error.format()}", file=sys.stderr)
        return EXIT_FAILURE
    try:
        write_output(output_path, document)
    except OSError as error:
        print(f"error: cannot write output: {error}", file=sys.stderr)
        return EXIT_FAILURE
    return EXIT_OK


def main() -> int:
    """Точка входа: читает sys.argv."""
    return run(sys.argv[1:])


if __name__ == "__main__":
    raise SystemExit(main())
