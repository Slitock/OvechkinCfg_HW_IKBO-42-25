"""Общие вспомогательные функции для тестов."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TIMEOUT = 10


def run_cli(arguments: list[str], source: str = "", command=None):
    """Запускает CLI с заданными аргументами и текстом на stdin."""
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT)
    if command is None:
        command = [sys.executable, "-m", "src.main"]
    completed = subprocess.run(
        [*command, *arguments],
        input=source,
        text=True,
        capture_output=True,
        cwd=ROOT,
        env=env,
        timeout=TIMEOUT,
    )
    return completed
