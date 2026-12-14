"""A test picture for scanout.py: 240 lines x 47 bytes in the SRAM, a solid
border and a checkerboard of 8-line rows, as pattern.hex ($readmemh, the
reference model) and pattern.bin (wee2sim)."""
import pathlib
out = pathlib.Path(__file__).parent / "build"
out.mkdir(exist_ok=True)
b = bytes(0xFF if (y < 4 or y >= 236 or x in (0, 46)) else (0xF0 if (x + y // 8) % 2 else 0x0F)
          for y in range(240) for x in range(47))
(out / "pattern.bin").write_bytes(b)
(out / "pattern.hex").write_text("".join(f"{v:02x}\n" for v in b))
