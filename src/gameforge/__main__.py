"""Ponto de entrada para execução via `python3 -m gameforge`."""

from __future__ import annotations

import sys

MIN_PYTHON = (3, 10)


def check_python_version() -> None:
    """Verifica se o runtime atende ao mínimo Python 3.10+ (código de saída 3)."""
    if sys.version_info < MIN_PYTHON:
        current = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
        sys.stderr.write(
            f"ERRO DE AMBIENTE: GameForge exige Python {MIN_PYTHON[0]}.{MIN_PYTHON[1]}+ "
            f"(versão detectada: {current}). Instale Python 3.10 ou superior e tente novamente.\n"
        )
        raise SystemExit(3)


def run() -> int:
    check_python_version()
    from gameforge.cli import main

    return main()


if __name__ == "__main__":
    raise SystemExit(run())
