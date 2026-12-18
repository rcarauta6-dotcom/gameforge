"""Testes unitários do gerador procedural de sprites PNG e efeitos WAV (T003)."""

from __future__ import annotations

import json
import struct
import tempfile
import time
import unittest
import wave
import zlib
from pathlib import Path

from gameforge.assets_gen import (
    SAMPLE_RATE,
    generate_asset_pack,
    generate_sfx,
    generate_sprite,
    list_asset_presets,
)
from gameforge.errors import (
    AssetPresetNotFoundError,
    PathSecurityError,
    ScaffoldConflictError,
)
from gameforge.state import init_project


def verify_png_bytes(data: bytes) -> tuple[int, int]:
    """Valida assinatura PNG, todos os chunks com CRC32, IHDR, descompressão IDAT e IEND."""
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "Assinatura PNG inválida"
    pos = 8
    width = height = 0
    idat_chunks: list[bytes] = []
    seen_iend = False
    while pos < len(data):
        length = struct.unpack(">I", data[pos : pos + 4])[0]
        chunk_type = data[pos + 4 : pos + 8]
        chunk_data = data[pos + 8 : pos + 8 + length]
        crc_read = struct.unpack(">I", data[pos + 8 + length : pos + 12 + length])[0]
        crc_calc = zlib.crc32(chunk_type + chunk_data) & 0xFFFFFFFF
        assert crc_read == crc_calc, f"CRC32 inválido no chunk {chunk_type!r}"
        if chunk_type == b"IHDR":
            width, height, bit_depth, color_type = struct.unpack(">IIBB", chunk_data[:10])
            assert bit_depth == 8 and color_type == 6  # RGBA 8-bit
        elif chunk_type == b"IDAT":
            idat_chunks.append(chunk_data)
        elif chunk_type == b"IEND":
            seen_iend = True
        pos += 12 + length
    assert seen_iend, "Chunk IEND ausente"
    raw_scanlines = zlib.decompress(b"".join(idat_chunks))
    assert len(raw_scanlines) == height * (1 + width * 4)
    return width, height


class TestAssetsGen(unittest.TestCase):
    def test_list_presets_returns_expected_sprites_palettes_and_sfx(self) -> None:
        catalog = list_asset_presets()
        self.assertGreaterEqual(len(catalog["sprites"]), 6)
        self.assertGreaterEqual(len(catalog["palettes"]), 4)
        self.assertGreaterEqual(len(catalog["sfx"]), 6)

    def test_generate_sprite_creates_valid_rgba_png_with_exact_dimensions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            res = generate_sprite(root, "player", palette="neon", scale=4)
            png_path = root / res["path"]
            self.assertTrue(png_path.is_file())
            w, h = verify_png_bytes(png_path.read_bytes())
            self.assertEqual((w, h), (64, 64))
            self.assertEqual((res["width"], res["height"]), (64, 64))

    def test_generate_sfx_creates_valid_16bit_mono_wav(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            res = generate_sfx(root, "coin")
            wav_path = root / res["path"]
            self.assertTrue(wav_path.is_file())
            with wave.open(str(wav_path), "rb") as wf:
                self.assertEqual(wf.getnchannels(), 1)
                self.assertEqual(wf.getsampwidth(), 2)
                self.assertEqual(wf.getframerate(), SAMPLE_RATE)
                self.assertGreater(wf.getnframes(), 0)

    def test_generate_pack_under_300ms_writes_manifest_and_checkpoint(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_project(root, "pixel-quest")

            t0 = time.perf_counter()
            res = generate_asset_pack(root, palette="forest", scale=4)
            elapsed_ms = (time.perf_counter() - t0) * 1000
            self.assertLess(elapsed_ms, 300.0, msg=f"Pack levou {elapsed_ms:.1f}ms")
            self.assertEqual(len(res["sprites"]), 6)
            self.assertEqual(len(res["sfx"]), 6)
            self.assertIsNotNone(res["checkpoint_id"])

            manifest = json.loads((root / res["manifest_path"]).read_text(encoding="utf-8"))
            self.assertEqual(len(manifest["sprites"]), 6)
            self.assertEqual(len(manifest["sfx"]), 6)

            for sp in manifest["sprites"]:
                verify_png_bytes((root / sp["path"]).read_bytes())
            for sf in manifest["sfx"]:
                with wave.open(str(root / sf["path"]), "rb") as wf:
                    self.assertGreater(wf.getnframes(), 0)

    def test_conflict_protection_invalid_presets_and_path_traversal(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            generate_sprite(root, "player")
            player_png = root / "assets" / "sprites" / "player.png"
            player_png.write_bytes(b"custom-art")

            with self.assertRaises(ScaffoldConflictError):
                generate_sprite(root, "player", force=False)
            self.assertEqual(player_png.read_bytes(), b"custom-art")

            # Com --force sobrescreve
            generate_sprite(root, "player", force=True)
            verify_png_bytes(player_png.read_bytes())

            with self.assertRaises(AssetPresetNotFoundError):
                generate_sprite(root, "inexistente")
            with self.assertRaises(AssetPresetNotFoundError):
                generate_sfx(root, "inexistente")
            with self.assertRaises(PathSecurityError):
                generate_sprite(root, "player", output="../fora.png")


if __name__ == "__main__":
    unittest.main()
