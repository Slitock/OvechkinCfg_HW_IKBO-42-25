"""Тесты лексического анализатора."""

from __future__ import annotations

import unittest

from src.errors import ConfigError
from src.lexer import build_lexer


def tokenize(text: str) -> list[tuple[str, str, int]]:
    """Возвращает список токенов: тип, значение и строка."""
    lexer = build_lexer()
    lexer.input(text)
    lexer.lineno = 1
    result = []
    while True:
        token = lexer.token()
        if token is None:
            break
        result.append((token.type, token.value, token.lineno))
    return result


class LexerTest(unittest.TestCase):
    """Проверяет токены, комментарии и ошибки лексера."""

    def test_numbers_with_signs(self) -> None:
        """Числа могут иметь знак плюс или минус."""
        tokens = tokenize("+3.14 -0.5 12.0")
        values = [value for _, value, _ in tokens]
        self.assertEqual(values, ["+3.14", "-0.5", "12.0"])
        self.assertTrue(all(kind == "NUMBER" for kind, _, _ in tokens))

    def test_string_and_name(self) -> None:
        """Строка хранится без кавычек, имя соответствует шаблону."""
        tokens = tokenize("'hello world' item42")
        self.assertEqual(tokens[0], ("STRING", "hello world", 1))
        self.assertEqual(tokens[1], ("NAME", "item42", 1))

    def test_keywords_and_punctuation(self) -> None:
        """Ключевые слова и знаки разбираются в отдельные токены."""
        tokens = tokenize("table(a => ^{b}, c);")
        kinds = [kind for kind, _, _ in tokens]
        expected = [
            "TABLE",
            "LPAREN",
            "NAME",
            "ARROW",
            "REF_OPEN",
            "NAME",
            "RBRACE",
            "COMMA",
            "NAME",
            "RPAREN",
            "SEMI",
        ]
        self.assertEqual(kinds, expected)

    def test_comments_and_line_numbers(self) -> None:
        """Комментарии пропускаются, номера строк не сбиваются."""
        source = (
            '" comment\n'
            "var x = 1.5;\n"
            "--[[\n"
            "block\n"
            "]]\n"
            "'tail'"
        )
        tokens = tokenize(source)
        self.assertEqual(
            tokens,
            [
                ("VAR", "var", 2),
                ("NAME", "x", 2),
                ("EQ", "=", 2),
                ("NUMBER", "1.5", 2),
                ("SEMI", ";", 2),
                ("STRING", "tail", 6),
            ],
        )

    def test_unterminated_string(self) -> None:
        """Незакрытая строка даёт понятную ошибку с позицией."""
        with self.assertRaises(ConfigError) as caught:
            tokenize("'abc")
        message = caught.exception.format()
        self.assertIn("unterminated string literal", message)
        self.assertIn("line 1, column 1", message)

    def test_unterminated_block_comment(self) -> None:
        """Незакрытый многострочный комментарий распознаётся."""
        with self.assertRaises(ConfigError) as caught:
            tokenize("--[[ comment")
        message = caught.exception.format()
        self.assertIn("unterminated block comment", message)

    def test_unexpected_character(self) -> None:
        """Недопустимый символ сообщает позицию."""
        with self.assertRaises(ConfigError) as caught:
            tokenize("var x = 1.5;\n@")
        message = caught.exception.format()
        self.assertIn("unexpected character '@'", message)
        self.assertIn("line 2, column 1", message)

    def test_invalid_number_literal(self) -> None:
        """Число без дробной части отклоняется как неверная запись."""
        for source in ("1", "+1", "-1."):
            with self.subTest(source=source):
                with self.assertRaises(ConfigError) as caught:
                    tokenize(source)
                message = caught.exception.format()
                self.assertIn("invalid number literal", message)

    def test_lone_minus_is_unexpected_character(self) -> None:
        """Отдельный знак минус не считается началом числа."""
        with self.assertRaises(ConfigError) as caught:
            tokenize("-")
        self.assertIn("unexpected character '-'", caught.exception.format())


if __name__ == "__main__":
    unittest.main()
