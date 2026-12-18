"""Gerador procedural zero-dependências de sprites PNG (RGBA) e efeitos sonoros WAV (16-bit PCM) (T004)."""

from __future__ import annotations

import io
import math
import struct
import wave
import zlib
from pathlib import Path
from typing import Any

from gameforge.checkpoints import save_checkpoint
from gameforge.errors import (
    AssetPresetNotFoundError,
    ProjectNotFoundError,
    ScaffoldConflictError,
)
from gameforge.io_utils import (
    atomic_write_bytes,
    atomic_write_json,
    normalize_relative_posix,
    safe_resolve_relative,
)
from gameforge.state import load_state, utc_local_now_iso

SAMPLE_RATE = 22050
MIN_SCALE = 1
MAX_SCALE = 16
ASSETS_MANIFEST_REL = "assets/assets-manifest.json"

# Paletas coesas: mapeiam caracteres dos templates 16x16 para RGBA (R, G, B, A)
PALETTES: dict[str, dict[str, tuple[int, int, int, int]]] = {
    "retro": {
        ".": (0, 0, 0, 0),
        "K": (20, 24, 36, 255),
        "P": (77, 171, 247, 255),
        "S": (255, 212, 59, 255),
        "E": (250, 82, 82, 255),
        "G": (64, 192, 87, 255),
        "W": (248, 249, 250, 255),
        "T": (134, 142, 150, 255),
        "D": (73, 80, 87, 255),
    },
    "neon": {
        ".": (0, 0, 0, 0),
        "K": (12, 10, 28, 255),
        "P": (0, 245, 212, 255),
        "S": (254, 228, 64, 255),
        "E": (241, 91, 181, 255),
        "G": (155, 93, 229, 255),
        "W": (255, 255, 255, 255),
        "T": (88, 64, 148, 255),
        "D": (38, 28, 74, 255),
    },
    "forest": {
        ".": (0, 0, 0, 0),
        "K": (28, 25, 23, 255),
        "P": (56, 176, 0, 255),
        "S": (255, 195, 0, 255),
        "E": (214, 40, 40, 255),
        "G": (112, 224, 0, 255),
        "W": (250, 243, 221, 255),
        "T": (156, 102, 68, 255),
        "D": (92, 61, 46, 255),
    },
    "dungeon": {
        ".": (0, 0, 0, 0),
        "K": (16, 16, 20, 255),
        "P": (173, 181, 189, 255),
        "S": (245, 159, 0, 255),
        "E": (201, 42, 42, 255),
        "G": (121, 80, 242, 255),
        "W": (241, 243, 245, 255),
        "T": (108, 117, 125, 255),
        "D": (52, 58, 64, 255),
    },
}

# Matrizes pixel art 16x16 (16 linhas x 16 caracteres)
SPRITE_GRIDS: dict[str, tuple[str, ...]] = {
    "player": (
        "....KKKKKKKK....",
        "...KPPPPPPPPK...",
        "..KPPPPPPPPPPK..",
        "..KPPWWWWWWPPK..",
        "..KPWKWWWWKWPK..",
        "..KPWKWWWWKWPK..",
        "..KPPWWWWWWPPK..",
        "...KKKKKKKKKK...",
        "..KPPPPSSPPPPK..",
        ".KPPPPPSSPPPPPK.",
        ".KPPPPPSSPPPPPK.",
        "..KPPPPPPPPPPK..",
        "...KPPPKKPPPK...",
        "...KDDK..KDDK...",
        "..KDDDK..KDDDK..",
        "..KKKK....KKKK..",
    ),
    "enemy": (
        "................",
        "....KKKKKKKK....",
        "..KKEEEEEEEEKK..",
        ".KEEEEEEEEEEEEK.",
        ".KEEWKEEEEKWEEK.",
        ".KEEWWEEEEWWEKK.",
        ".KEEEEEEEEEEEEK.",
        ".KEEEKKKKKKEEEK.",
        ".KEEKWWWWWWKEEK.",
        ".KEEEEEEEEEEEEK.",
        "..KEEEEEEEEEEK..",
        "..KEKKEEEKKKEK..",
        ".KEEK.KEEK.KEEK.",
        ".KKKK.KKKK.KKKK.",
        "................",
        "................",
    ),
    "collectible": (
        "......KKKK......",
        "....KKSSSSKK....",
        "...KSSWWWWSSK...",
        "..KSSWSSSSSSSK..",
        "..KSWSSKKSSSSK..",
        ".KSSWSSKSSSSSSK.",
        ".KSSWSSKSSSSSSK.",
        ".KSSSSSKSSSSSSK.",
        ".KSSSSSKSSSSSSK.",
        ".KSSSSSKSSSSSSK.",
        "..KSSSSKKSSSSK..",
        "..KSSSSSSSSSSK..",
        "...KSSSSSSSSK...",
        "....KKSSSSKK....",
        "......KKKK......",
        "................",
    ),
    "tile": (
        "KKKKKKKKKKKKKKKK",
        "KGGGGGGGGGGGGGGK",
        "KGWWGGGGGGWGGGGK",
        "KGGGGGGGGGGGGGGK",
        "KKKKKKKKKKKKKKKK",
        "KTTTTKTTTTKTTTTK",
        "KTTTTKTTTTKTTTTK",
        "KDDDDKDDDDKDDDDK",
        "KKKKKKKKKKKKKKKK",
        "KTTKTTTTKTTTTKTK",
        "KTTKTTTTKTTTTKTK",
        "KDDKDDDDKDDDDKDK",
        "KKKKKKKKKKKKKKKK",
        "KTTTTKTTTTKTTTTK",
        "KDDDDKDDDDKDDDDK",
        "KKKKKKKKKKKKKKKK",
    ),
    "heart": (
        "................",
        "..KKKK....KKKK..",
        ".KEEEEK..KEEEEK.",
        "KEEWEEEKKEEEEEEK",
        "KEWWEEEEEEEEEEEK",
        "KEWEEEEEEEEEEEEK",
        "KEEEEEEEEEEEEEEK",
        ".KEEEEEEEEEEEEK.",
        "..KEEEEEEEEEEK..",
        "...KEEEEEEEEK...",
        "....KEEEEEEK....",
        ".....KEEEEK.....",
        "......KEEK......",
        ".......KK.......",
        "................",
        "................",
    ),
    "portal": (
        ".....KKKKKK.....",
        "...KKGGGGGGKK...",
        "..KGGPPPPPPGGK..",
        ".KGGPPWWWWPPGGK.",
        ".KGPWWSSSSWWPGK.",
        "KGPPWSWWWWSSPPGK",
        "KGPWSWWKKWWSWPGK",
        "KGPWSWKKKKWSWPGK",
        "KGPWSWKKKKWSWPGK",
        "KGPWSWWKKWWSWPGK",
        "KGPPWSWWWWSSPPGK",
        ".KGPWWSSSSWWPGK.",
        ".KGGPPWWWWPPGGK.",
        "..KGGPPPPPPGGK..",
        "...KKGGGGGGKK...",
        ".....KKKKKK.....",
    ),
}

SFX_PRESETS: dict[str, dict[str, Any]] = {
    "jump": {"description": "Sweep ascendente clássico de pulo 2D", "duration_s": 0.18},
    "coin": {"description": "Arpejo brilhante de coleta de moeda/estrela", "duration_s": 0.20},
    "hit": {"description": "Impacto curto grave com ruído para dano/colisão", "duration_s": 0.16},
    "victory": {"description": "Fanfarra ascendente de 4 notas de vitória", "duration_s": 0.45},
    "click": {"description": "Pulso curto limpo para navegação de menus/UI", "duration_s": 0.05},
    "laser": {"description": "Sweep descendente rápido para disparo/ação", "duration_s": 0.15},
}


def _png_chunk(chunk_type: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", crc)


def encode_png_rgba(width: int, height: int, rgba_rows: list[bytes]) -> bytes:
    """Codifica matriz RGBA 8-bit em bytes PNG válidos usando apenas `struct` e `zlib`."""
    raw = bytearray()
    for row in rgba_rows:
        raw.append(0)  # Filter type 0 (None)
        raw.extend(row)
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    compressed = zlib.compress(bytes(raw), level=6)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"IDAT", compressed)
        + _png_chunk(b"IEND", b"")
    )


def render_sprite_png_bytes(preset: str, *, palette: str = "retro", scale: int = 4) -> tuple[bytes, int, int]:
    cleaned_preset = preset.strip().lower()
    if cleaned_preset not in SPRITE_GRIDS:
        raise AssetPresetNotFoundError(
            f"Preset de sprite desconhecido: `{preset}`.",
            suggestion=f"Use um dos presets válidos: {', '.join(SPRITE_GRIDS.keys())}.",
        )
    cleaned_palette = palette.strip().lower()
    if cleaned_palette not in PALETTES:
        raise AssetPresetNotFoundError(
            f"Paleta desconhecida: `{palette}`.",
            suggestion=f"Use uma das paletas válidas: {', '.join(PALETTES.keys())}.",
        )
    if not (MIN_SCALE <= scale <= MAX_SCALE):
        raise AssetPresetNotFoundError(
            f"Escala inválida: `{scale}` (permitido entre {MIN_SCALE} e {MAX_SCALE}).",
            suggestion="Use por exemplo `--scale 4` (gera sprite 64x64).",
        )

    grid = SPRITE_GRIDS[cleaned_preset]
    pal = PALETTES[cleaned_palette]
    base_h = len(grid)
    base_w = len(grid[0])
    width = base_w * scale
    height = base_h * scale

    rgba_rows: list[bytes] = []
    for line in grid:
        row_buf = bytearray()
        for ch in line:
            pixel = bytes(pal.get(ch, (0, 0, 0, 0)))
            row_buf.extend(pixel * scale)
        row_bytes = bytes(row_buf)
        for _ in range(scale):
            rgba_rows.append(row_bytes)

    return encode_png_rgba(width, height, rgba_rows), width, height


def render_sfx_wav_bytes(preset: str) -> tuple[bytes, int]:
    """Sintetiza efeito sonoro WAV 16-bit PCM mono 22050 Hz usando apenas `math`, `struct` e `wave`."""
    cleaned = preset.strip().lower()
    meta = SFX_PRESETS.get(cleaned)
    if meta is None:
        raise AssetPresetNotFoundError(
            f"Preset de efeito sonoro desconhecido: `{preset}`.",
            suggestion=f"Use um dos presets válidos: {', '.join(SFX_PRESETS.keys())}.",
        )

    duration = float(meta["duration_s"])
    total_frames = int(SAMPLE_RATE * duration)
    samples = bytearray()
    phase = 0.0
    noise_seed = 0x12345678

    for i in range(total_frames):
        t = i / SAMPLE_RATE
        progress = i / max(1, total_frames - 1)
        # Envelope suave para evitar cliques
        attack = min(1.0, progress / 0.05) if progress < 0.05 else 1.0
        release = max(0.0, 1.0 - progress)
        env = attack * release

        if cleaned == "jump":
            freq = 220.0 + 440.0 * progress
            phase += 2.0 * math.pi * freq / SAMPLE_RATE
            val = math.sin(phase) * 0.7 * env
        elif cleaned == "coin":
            freq = 987.77 if progress < 0.35 else 1318.51
            phase += 2.0 * math.pi * freq / SAMPLE_RATE
            val = (0.75 if math.sin(phase) >= 0 else -0.75) * 0.45 * env
        elif cleaned == "hit":
            noise_seed = (1103515245 * noise_seed + 12345) & 0x7FFFFFFF
            noise = ((noise_seed / 0x3FFFFFFF) - 1.0)
            freq = 180.0 - 120.0 * progress
            phase += 2.0 * math.pi * freq / SAMPLE_RATE
            val = (0.5 * math.sin(phase) + 0.5 * noise) * 0.75 * env
        elif cleaned == "victory":
            notes = (523.25, 659.25, 783.99, 1046.50)
            idx = min(3, int(progress * 4))
            freq = notes[idx]
            phase += 2.0 * math.pi * freq / SAMPLE_RATE
            local_env = max(0.2, 1.0 - ((progress * 4) - idx) * 0.6)
            val = math.sin(phase) * 0.65 * local_env * min(1.0, (1.0 - progress) * 5.0)
        elif cleaned == "click":
            freq = 920.0 - 200.0 * progress
            phase += 2.0 * math.pi * freq / SAMPLE_RATE
            val = math.sin(phase) * 0.6 * env
        else:  # laser
            freq = 1100.0 - 880.0 * progress
            phase += 2.0 * math.pi * freq / SAMPLE_RATE
            val = (1.0 if math.sin(phase) >= 0 else -1.0) * 0.45 * env

        clamped = max(-0.98, min(0.98, val))
        samples.extend(struct.pack("<h", int(clamped * 32767)))

    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(bytes(samples))
    return buf.getvalue(), int(round(duration * 1000))


def list_asset_presets() -> dict[str, Any]:
    return {
        "sprites": list(SPRITE_GRIDS.keys()),
        "palettes": list(PALETTES.keys()),
        "sfx": [{"preset": k, **v} for k, v in SFX_PRESETS.items()],
    }


def generate_sprite(
    project_root: Path,
    preset: str,
    *,
    palette: str = "retro",
    scale: int = 4,
    output: str | None = None,
    force: bool = False,
) -> dict[str, Any]:
    png_bytes, width, height = render_sprite_png_bytes(preset, palette=palette, scale=scale)
    rel_path = output or f"assets/sprites/{preset.strip().lower()}.png"
    normalized = normalize_relative_posix(project_root, rel_path)
    abs_target = safe_resolve_relative(project_root, normalized)

    if abs_target.exists() and not force:
        raise ScaffoldConflictError(
            f"O asset `{normalized}` já existe e não foi sobrescrito.",
            suggestion="Use `--force` para substituir explicitamente ou informe outro caminho em `--output`.",
        )

    atomic_write_bytes(abs_target, png_bytes)
    return {
        "preset": preset.strip().lower(),
        "palette": palette.strip().lower(),
        "scale": scale,
        "path": normalized,
        "width": width,
        "height": height,
        "bytes": len(png_bytes),
    }


def generate_sfx(
    project_root: Path,
    preset: str,
    *,
    output: str | None = None,
    force: bool = False,
) -> dict[str, Any]:
    wav_bytes, duration_ms = render_sfx_wav_bytes(preset)
    rel_path = output or f"assets/audio/{preset.strip().lower()}.wav"
    normalized = normalize_relative_posix(project_root, rel_path)
    abs_target = safe_resolve_relative(project_root, normalized)

    if abs_target.exists() and not force:
        raise ScaffoldConflictError(
            f"O arquivo de áudio `{normalized}` já existe e não foi sobrescrito.",
            suggestion="Use `--force` para substituir explicitamente ou informe outro caminho em `--output`.",
        )

    atomic_write_bytes(abs_target, wav_bytes)
    return {
        "preset": preset.strip().lower(),
        "path": normalized,
        "sample_rate": SAMPLE_RATE,
        "duration_ms": duration_ms,
        "bytes": len(wav_bytes),
    }


def generate_asset_pack(
    project_root: Path,
    *,
    palette: str = "retro",
    scale: int = 4,
    force: bool = False,
) -> dict[str, Any]:
    """Gera o pacote completo da Fase 4 (6 PNGs + 6 WAVs + assets-manifest.json + checkpoint) (RF-04)."""
    # Pré-validação de parâmetros e conflitos antes de escrever qualquer arquivo
    sprite_plan: list[tuple[str, str, Path, bytes, int, int]] = []
    sfx_plan: list[tuple[str, str, Path, bytes, int]] = []
    conflicts: list[str] = []

    for preset in SPRITE_GRIDS:
        png_bytes, w, h = render_sprite_png_bytes(preset, palette=palette, scale=scale)
        rel = f"assets/sprites/{preset}.png"
        abs_p = safe_resolve_relative(project_root, rel)
        if abs_p.exists() and not force:
            conflicts.append(rel)
        sprite_plan.append((preset, rel, abs_p, png_bytes, w, h))

    for preset in SFX_PRESETS:
        wav_bytes, dur_ms = render_sfx_wav_bytes(preset)
        rel = f"assets/audio/{preset}.wav"
        abs_p = safe_resolve_relative(project_root, rel)
        if abs_p.exists() and not force:
            conflicts.append(rel)
        sfx_plan.append((preset, rel, abs_p, wav_bytes, dur_ms))

    if conflicts:
        raise ScaffoldConflictError(
            f"Conflito detectado: {len(conflicts)} asset(s) já existe(m) ({', '.join(conflicts[:5])}).",
            suggestion="Repita com `--force` para regenerar o pacote completo.",
        )

    created_sprites: list[dict[str, Any]] = []
    created_sfx: list[dict[str, Any]] = []
    for preset, rel, abs_p, png_bytes, w, h in sprite_plan:
        atomic_write_bytes(abs_p, png_bytes)
        created_sprites.append({"preset": preset, "path": rel, "width": w, "height": h, "bytes": len(png_bytes)})

    for preset, rel, abs_p, wav_bytes, dur_ms in sfx_plan:
        atomic_write_bytes(abs_p, wav_bytes)
        created_sfx.append(
            {"preset": preset, "path": rel, "sample_rate": SAMPLE_RATE, "duration_ms": dur_ms, "bytes": len(wav_bytes)}
        )

    manifest_payload = {
        "schema_version": "1.0",
        "generated_at": utc_local_now_iso(),
        "palette": palette.strip().lower(),
        "scale": scale,
        "sprites": created_sprites,
        "sfx": created_sfx,
    }
    atomic_write_json(safe_resolve_relative(project_root, ASSETS_MANIFEST_REL), manifest_payload)

    checkpoint_id: str | None = None
    try:
        load_state(project_root)
        cp = save_checkpoint(
            project_root,
            summary=f"Pacote procedural de assets gerado (paleta `{palette}`, {len(created_sprites)} PNGs + {len(created_sfx)} WAVs)",
        )
        checkpoint_id = cp.checkpoint_id
    except ProjectNotFoundError:
        checkpoint_id = None

    return {
        "palette": palette.strip().lower(),
        "scale": scale,
        "sprites": created_sprites,
        "sfx": created_sfx,
        "manifest_path": ASSETS_MANIFEST_REL,
        "checkpoint_id": checkpoint_id,
    }
