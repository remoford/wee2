"""Prototype of the terminal's video: one SRAM READ a frame streams the
whole picture. A line is 456 clocks (not NTSC colour's 455: no colour here,
and 456 = 57 bytes, so lines stay byte-aligned and the SRAM can stream
line after line); sync and blanking are zero bytes in the framebuffer.
Text rows are stored twice in a row, so a READ starting at any row
streams 16 rows without wrapping: scrolling is the READ's start address.

    python3 scanproto.py FONT TOP      (FONT 5_7 or 6_10; TOP 0..15)
writes build/proto_<FONT>_lo/hi.bin and build/proto_<FONT>_sram.bin."""
import importlib, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / "scripts"))
import wasm

LINE, LINES = 456, 262
FRAME = LINE * LINES
HSYNC = 34
LBYTES = LINE // 8                   # 57 bytes a line
PIX0 = 8                             # pixels from byte 8 (clock 64): back porch 30 clocks
COLS, ROWS = 64, 16


def sync(t):
    line, x = divmod(t % FRAME, LINE)
    if line in (0, 1, 2):
        return 0 if x < LINE - HSYNC else 1
    return 0 if x < HSYNC else 1


def picture(font):
    f = importlib.import_module(f"font_{font}")
    H = f.CELL_H * ROWS
    P0 = 22 + (240 - H) // 2          # the first picture line, centred
    return f, H, P0


def build(font, top):
    f, H, P0 = picture(font)
    row_bytes = f.CELL_H * LBYTES
    c = wasm.Code()
    c.op({}, note="reset")
    c.op({}, jump="frame")
    c.label("frame")
    start = P0 * LINE - 32            # the READ's last bit ends the line before the picture
    c.idle(start)
    c.spi_const("cs_sram_n", 0x03 << 24 | top * row_bytes, 32)
    c.idle(H * LINE, cs_sram_n=0)
    c.idle(FRAME - start - 32 - H * LINE - 1)
    c.op({}, jump="frame")
    return c.assemble(frame=FRAME, sync_fn=sync)


def sram(font, text):
    f, H, P0 = picture(font)
    mem = bytearray(2 * ROWS * f.CELL_H * LBYTES)
    for copy in range(2):
        for r in range(ROWS):
            s = text[r].ljust(COLS)[:COLS]
            for y in range(f.CELL_H):
                bits = 0
                for ch in s:
                    bits = bits << 6 | f.GLYPHS.get(ord(ch), [0] * f.CELL_H)[y] >> (f.CELL_W - 6)
                line = bits.to_bytes(COLS * 6 // 8, "big")
                a = ((copy * ROWS + r) * f.CELL_H + y) * LBYTES + PIX0
                mem[a:a + len(line)] = line
    return mem


TEXT = [
    "wee2 terminal: 64 x 16, " + "{font}" + " cells, one SRAM read a frame.",
    "0123456789012345678901234567890123456789012345678901234567890123",
    "The quick brown fox jumps over the lazy dog. THE QUICK BROWN FOX",
    "!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~  gjpqy descenders  Ag @#",
    ": SQUARE ( n -- n^2 )  DUP * ;   ok",
    "5 SQUARE . 25  ok",
] + [f"row {r:2d} " + "-" * (40 + r) for r in range(6, 15)] + [
    "last row: column 64 is the semicolon at the far right edge -->;"]

if __name__ == "__main__":
    font, top = sys.argv[1], int(sys.argv[2])
    out = pathlib.Path(__file__).parent / "build"
    out.mkdir(exist_ok=True)
    a = build(font, top)
    a.write(out / f"proto_{font}")
    f, H, P0 = picture(font)
    text = [t.replace("{font}", f"{f.CELL_W}x{f.CELL_H}") for t in TEXT]
    (out / f"proto_{font}_sram.bin").write_bytes(sram(font, text))
    print(font, "cell", f.CELL_W, "x", f.CELL_H, "picture lines", P0, "..", P0 + H - 1, len(a), "states")
