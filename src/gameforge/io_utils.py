"""Utilitários de escrita atômica UTF-8 sem BOM e proteção de caminhos."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

from gameforge.errors import GameForgeIOError, PathSecurityError


def safe_resolve_relative(project_root: Path, relative_path: str) -> Path:
    """Resolve um caminho relativo garantindo que permaneça dentro da raiz do projeto."""
    if not relative_path or relative_path.strip() == "":
        raise PathSecurityError(
            "Caminho relativo vazio não é permitido.",
            suggestion="Informe um caminho relativo dentro da pasta do projeto (ex.: docs/game/gdd.md).",
        )

    candidate_input = Path(relative_path)
    if candidate_input.is_absolute():
        raise PathSecurityError(
            f"Caminho absoluto não é permitido no estado do projeto: {relative_path}",
            suggestion="Use um caminho relativo à raiz do projeto (ex.: docs/game/gdd.md).",
        )

    root_resolved = project_root.resolve()
    resolved = (root_resolved / candidate_input).resolve()

    if not resolved.is_relative_to(root_resolved):
        raise PathSecurityError(
            f"Caminho fora da raiz do projeto bloqueado por segurança: {relative_path}",
            suggestion="Mantenha todos os artefatos dentro da pasta do projeto.",
        )

    return resolved


def normalize_relative_posix(project_root: Path, relative_path: str) -> str:
    """Valida e normaliza um caminho relativo para formato POSIX (com `/`)."""
    resolved = safe_resolve_relative(project_root, relative_path)
    return resolved.relative_to(project_root.resolve()).as_posix()


def atomic_write_text(path: Path, content: str) -> None:
    """Grava texto em UTF-8 sem BOM com quebra LF usando tempfile + os.replace."""
    normalized = content.replace("\r\n", "\n").replace("\r", "\n")
    parent = path.parent

    try:
        parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise GameForgeIOError(
            f"Não foi possível criar o diretório `{parent}`: {exc}",
            suggestion="Verifique as permissões de escrita e o espaço em disco disponíveis.",
        ) from exc

    tmp_path: str | None = None
    try:
        fd, tmp_path = tempfile.mkstemp(dir=parent, prefix=f".{path.name}.tmp.")
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(normalized)
                handle.flush()
                os.fsync(handle.fileno())
        except BaseException:
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.unlink(tmp_path)
                except OSError:
                    pass
            raise
        os.replace(tmp_path, path)
        tmp_path = None
    except GameForgeIOError:
        raise
    except OSError as exc:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
        raise GameForgeIOError(
            f"Falha ao gravar `{path}` de forma atômica: {exc}",
            suggestion="Verifique permissões de escrita e espaço disponível em disco antes de tentar novamente.",
        ) from exc


def atomic_write_json(path: Path, payload: Any) -> None:
    """Serializa payload JSON formatado em UTF-8 sem BOM com escrita atômica."""
    rendered = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    atomic_write_text(path, rendered)


def atomic_write_bytes(path: Path, data: bytes) -> None:
    """Grava bytes binários (ex.: PNG, WAV) de forma atômica via tempfile + os.replace."""
    parent = path.parent
    try:
        parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise GameForgeIOError(
            f"Não foi possível criar o diretório `{parent}`: {exc}",
            suggestion="Verifique as permissões de escrita e o espaço em disco disponíveis.",
        ) from exc

    tmp_path: str | None = None
    try:
        fd, tmp_path = tempfile.mkstemp(dir=parent, prefix=f".{path.name}.tmp.")
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(data)
                handle.flush()
                os.fsync(handle.fileno())
        except BaseException:
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.unlink(tmp_path)
                except OSError:
                    pass
            raise
        os.replace(tmp_path, path)
        tmp_path = None
    except GameForgeIOError:
        raise
    except OSError as exc:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
        raise GameForgeIOError(
            f"Falha ao gravar `{path}` de forma atômica: {exc}",
            suggestion="Verifique permissões de escrita e espaço disponível em disco.",
        ) from exc
