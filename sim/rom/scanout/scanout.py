"""Scanout-only frame: 240 lines x 376 pixels, 1 bpp, streamed from SRAM.
Line: x 0..33 hsync | 34..65 READ cmd+addr | 66..441 pixels (miso = luma) | rest blank."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / "scripts"))
import wasm

TOP, ROWS, BYTES = 22, 240, 47
c = wasm.Code()
c.op({}, note="reset")                 # code 0: idle
c.op({}, jump="frame")
c.label("frame")
for line in range(wasm.LINES):
    c.idle(wasm.HSYNC)
    if TOP <= line < TOP + ROWS:
        addr = (line - TOP) * BYTES
        c.spi_const("cs_sram_n", (0x03 << 24) | addr, 32)
        c.idle(BYTES * 8, cs_sram_n=0)
        rest = wasm.LINE - wasm.HSYNC - 32 - BYTES * 8
    else:
        rest = wasm.LINE - wasm.HSYNC
    c.idle(rest - 1)
    c.op({}, jump="frame" if line == wasm.LINES - 1 else None)
a = c.assemble()
out = pathlib.Path(__file__).parent / "build"
out.mkdir(exist_ok=True)
a.write(out / "scanout")
print(len(a), "states")
