"""Лексический анализ учебного конфигурационного языка.

Лексер построен на библиотеке PLY (Python Lex-Yacc).
"""

from __future__ import annotations

import sys

import ply.lex as lex

from src.errors import ConfigError

RESERVED = {"var": "VAR", "table": "TABLE"}
MIN_SIGNED_NUMBER = 2

tokens = (
    "VAR",
    "TABLE",
    "NAME",
    "NUMBER",
    "STRING",
    "ARROW",
    "EQ",
    "REF_OPEN",
    "RBRACE",
    "LPAREN",
    "RPAREN",
    "COMMA",
    "SEMI",
)

t_ignore = " \t\r"
t_ARROW = r"=>"
t_EQ = r"="
t_REF_OPEN = r"\^\{"
t_RBRACE = r"\}"
t_LPAREN = r"\("
t_RPAREN = r"\)"
t_COMMA = r","
t_SEMI = r";"
t_NUMBER = r"[+-]?\d+\.\d+"


def column_of(lexer: lex.Lexer, position: int) -> int:
    """Вычисляет номер столбца по абсолютной позиции в тексте."""
    data = lexer.lexdata
    line_start = data.rfind("\n", 0, position) + 1
    return position - line_start + 1


def t_newline(token):
    r"\n+"
    token.lexer.lineno += len(token.value)


def t_SINGLE_COMMENT(token):
    r'"[^\n]*'
    return None


def t_BLOCK_COMMENT(token):
    r"--\[\[[\s\S]*?\]\]"
    token.lexer.lineno += token.value.count("\n")
    return None


def t_OPEN_COMMENT(token):
    r"--\[\["
    raise ConfigError(
        "unterminated block comment",
        token.lexer.lineno,
        column_of(token.lexer, token.lexpos),
    )


def t_STRING(token):
    r"'[^'\n]*'"
    token.value = token.value[1:-1]
    return token


def t_NAME(token):
    r"[a-zA-Z][a-zA-Z0-9]*"
    token.type = RESERVED.get(token.value, "NAME")
    return token


def t_error(token):
    """Сообщает о недопустимом символе или незакрытой строке."""
    line = token.lexer.lineno
    column = column_of(token.lexer, token.lexpos)
    char = token.value[0]
    if char == "'":
        message = "unterminated string literal"
    elif char.isdigit() or is_signed_number_start(token.value):
        message = "invalid number literal"
    else:
        message = f"unexpected character {char!r}"
    raise ConfigError(message, line, column)


def is_signed_number_start(text: str) -> bool:
    """Проверяет, начинается ли текст со знака и цифры."""
    if text[0] not in "+-" or len(text) < MIN_SIGNED_NUMBER:
        return False
    return text[1].isdigit()


def build_lexer() -> lex.Lexer:
    """Создаёт новый экземпляр лексера."""
    return lex.lex(module=sys.modules[__name__])
