"""Синтаксический анализ учебного конфигурационного языка.

Грамматика описана правилами PLY yacc и строит дерево из ast_nodes.
"""

from __future__ import annotations

import sys

import ply.yacc as yacc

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
from src.lexer import build_lexer, column_of, tokens

FIRST_LINE = 1
_active_lexer = None
_parser = None


def _position(p, index):
    """Возвращает строку и столбец символа в правиле."""
    line = p.lineno(index)
    column = column_of(_active_lexer, p.lexpos(index))
    return line, column


def p_program(p):
    """program : declarations value"""
    p[0] = Program(tuple(p[1]), p[2])


def p_declarations_many(p):
    """declarations : declarations declaration"""
    p[0] = p[1] + [p[2]]


def p_declarations_empty(p):
    """declarations : empty"""
    p[0] = []


def p_empty(p):
    """empty :"""
    p[0] = None


def p_declaration(p):
    """declaration : VAR NAME EQ value SEMI"""
    line, column = _position(p, 2)
    p[0] = Declaration(p[2], p[4], line, column)


def p_value_number(p):
    """value : NUMBER"""
    p[0] = Number(p[1])


def p_value_string(p):
    """value : STRING"""
    p[0] = String(p[1])


def p_value_reference(p):
    """value : REF_OPEN NAME RBRACE"""
    line, column = _position(p, 2)
    p[0] = Reference(p[2], line, column)


def p_value_table(p):
    """value : table"""
    p[0] = p[1]


def p_table_empty(p):
    """table : TABLE LPAREN RPAREN"""
    line, column = _position(p, 1)
    p[0] = Table((), line, column)


def p_table_entries(p):
    """table : TABLE LPAREN entries RPAREN"""
    line, column = _position(p, 1)
    p[0] = Table(tuple(p[3]), line, column)


def p_entries_many(p):
    """entries : entries COMMA entry"""
    p[0] = p[1] + [p[3]]


def p_entries_one(p):
    """entries : entry"""
    p[0] = [p[1]]


def p_entry(p):
    """entry : NAME ARROW value"""
    line, column = _position(p, 1)
    p[0] = Entry(p[1], p[3], line, column)


def _eof_position() -> tuple[int, int]:
    """Возвращает позицию после последнего символа текста."""
    lexer = _active_lexer
    column = column_of(lexer, len(lexer.lexdata))
    return lexer.lineno, column


def p_error(token):
    """Превращает синтаксическую ошибку в ConfigError."""
    if token is None:
        line, column = _eof_position()
        raise ConfigError("unexpected end of input", line, column)
    line = token.lineno
    column = column_of(token.lexer, token.lexpos)
    raise ConfigError(f"unexpected token {token.value!r}", line, column)


def _get_parser():
    """Лениво создаёт и кэширует yacc-парсер."""
    global _parser
    if _parser is None:
        _parser = yacc.yacc(
            module=sys.modules[__name__],
            write_tables=False,
            debug=False,
            errorlog=yacc.NullLogger(),
        )
    return _parser


def parse(text: str) -> Program:
    """Разбирает текст программы и возвращает её дерево."""
    global _active_lexer
    lexer = build_lexer()
    lexer.input(text)
    lexer.lineno = FIRST_LINE
    _active_lexer = lexer
    try:
        return _get_parser().parse(lexer=lexer, tracking=True)
    finally:
        _active_lexer = None
