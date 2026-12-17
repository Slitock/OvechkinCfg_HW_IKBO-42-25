"""Ошибки разбора и трансляции конфигурации."""


class ConfigError(Exception):
    """Ошибка с необязательной позицией в исходном тексте."""

    def __init__(
        self,
        message: str,
        line: int | None = None,
        column: int | None = None,
    ) -> None:
        """Сохраняет сообщение и позицию ошибки."""
        super().__init__(message)
        self.message = message
        self.line = line
        self.column = column

    def format(self) -> str:
        """Возвращает сообщение с номером строки и столбца."""
        if self.line is None or self.column is None:
            return self.message
        return f"line {self.line}, column {self.column}: {self.message}"
