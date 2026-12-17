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


def column_of(lexer: lex.Lexer, position: int) -> int:
    """Вычисляет номер столбца по абсолютной позиции в тексте."""
    data = lexer.lexdata
    line_start = data.rfind("\n", 0, position) + 1
    return position - line_start + 1


def t_newline(token):
    r"\n+"
    token.lexer.lineno += len(token.value)


def t_single_comment(token):
    r'"[^\n]*'
    return None


def t_block_comment(token):
    r"--\[\[[\s\S]*?\]\]"
    token.lexer.lineno += token.value.count("\n")
    return None


def t_open_comment(token):
    r"--\[\["
    raise ConfigError(
        "unterminated block comment",
        token.lexer.lineno,
        column_of(token.lexer, token.lexpos),
    )


def t_string(token):
    r"'[^'\n]*'"
    token.type = "STRING"
    token.value = token.value[1:-1]
    return token


def t_number(token):
    r"[+-]?\d+\.\d+"
    token.type = "NUMBER"
    return token


def t_name(token):
    r"[a-zA-Z][a-zA-Z0-9]*"
    token.type = RESERVED.get(token.value, "NAME")
    return token


def t_arrow(token):
    r"=>"
    token.type = "ARROW"
    return token


def t_eq(token):
    r"="
    token.type = "EQ"
    return token


def t_ref_open(token):
    r"\^\{"
    token.type = "REF_OPEN"
    return token


def t_rbrace(token):
    r"\}"
    token.type = "RBRACE"
    return token


def t_lparen(token):
    r"\("
    token.type = "LPAREN"
    return token


def t_rparen(token):
    r"\)"
    token.type = "RPAREN"
    return token


def t_comma(token):
    r","
    token.type = "COMMA"
    return token


def t_semi(token):
    r";"
    token.type = "SEMI"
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
