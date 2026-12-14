"""VT terminal, step 2: receive and draw.

Frame = 22 blank lines (vertical blanking, 0..21) + 240 scanout lines.
In blanking, once per frame: if the UART channel A RX FIFO has a byte, draw
its 8x8 glyph at the cursor and advance the cursor (wrapping; no control
characters or scrolling yet). 47 x 30 character cells.

Memory map
  SRAM 0x4000 + line*64 + byte   framebuffer, 240 lines x 47 bytes (1 bpp)
  SRAM 0x000300                  scratch: the received character
  SRAM 0x000310..311             cursor: col(6) row(5) pad(5), MSB first
  flash c*64 + 3 + 6*r           glyph row r of character c

No registers: the character never sits in the state. It goes UART -> SRAM
scratch, then is streamed SRAM -> mosi straight into the address bits of a
flash READ, and the flash's glyph bytes are streamed onto mosi as the data of
eight SRAM WRITEs, whose address bits come from the cursor (the only vars).
The overlapping commands are laid out so every mosi bit serves whichever
devices are selected at the time (see glyph()).

Relay: an instruction cannot put the miso bit it sees on mosi in the same
cycle (outputs are per state), so a bit the device drives in cycle x reaches
mosi in cycle x+2 through the 1-bit var `d`.
"""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / "scripts"))
import wasm
from font import glyphs

TOP, ROWS, BYTES, PITCH, FB = 22, 240, 47, 64, 0x4000
COLS, TROWS = 47, 30
SCRATCH, CURSOR = 0x000300, 0x000310
DIVISOR = 93                       # 14.31818 MHz / 16 / 93 = 9622 baud
GLYPH_OFS, GLYPH_STRIDE = 3, 6     # flash c*64 + 3 + 6r


def uart_cmd(reg, read, ch=0):
    return (read << 7) | (reg << 3) | (ch << 1)


def uart_write(c, reg, val):
    c.spi_const("cs_uart_n", uart_cmd(reg, 0) << 8 | val, 16)
    c.op({})


def glyph(c):
    """Stream the glyph of the scratch character to the cursor cell.
    Cycle 0 of this block is f-16 (f = first flash command cycle)."""
    S = SCRATCH
    sram_rd = (0x03 << 24) | S                     # bits 16..31 double as flash 03h, addr[23:16]=0
    assert (sram_rd >> 8) & 0xFF == 0x03
    sched = {}                                     # cycle -> dict(cs, mosi, cap)

    def at(x):
        return sched.setdefault(x, {"cs": set(), "mosi": 0, "cap": False})

    f = 16
    for i in range(32):                            # SRAM READ scratch, f-16..f+15
        at(i)["cs"].add("cs_sram_n"); at(i)["mosi"] = (sram_rd >> (31 - i)) & 1
    for x in range(f + 16, f + 24):                # SRAM drives c[7:0]
        at(x)["cs"].add("cs_sram_n")
    for x in range(f + 17, f + 25):                # relay c onto mosi f+18..f+25
        at(x)["cap"] = True
    for x in range(f + 18, f + 26):
        at(x)["mosi"] = "d"
    w_last = f + 26 + 48 * 7 + 39
    for x in range(f, w_last):                     # flash READ: cmd + data stream
        at(x)["cs"].add("cs_flash_n")
    for r in range(8):
        w = f + 26 + 48 * r
        j = (w + 32 - (f + 34)) // 8
        assert j == GLYPH_OFS + GLYPH_STRIDE * r
        for i in range(32):
            x = w + i
            at(x)["cs"].add("cs_sram_n")
            at(x)["mosi"] = ("addr", r, 31 - i)
        for i in range(8):
            at(w + 32 + i)["cs"].add("cs_sram_n"); at(w + 32 + i)["mosi"] = "d"
            at(w + 31 + i)["cap"] = True
    n = max(sched) + 1
    for x in range(n):
        s = at(x)
        mo = s["mosi"]

        def out(v, s=s, mo=mo):
            o = {cs: 0 for cs in s["cs"]}
            if mo == "d":
                o["mosi"] = v["d"]
            elif isinstance(mo, tuple):
                _, r, b = mo
                a = (0x02 << 24) | FB | v["row"] << 9 | r << 6 | v["col"]
                o["mosi"] = (a >> b) & 1
            else:
                o["mosi"] = mo
            return o

        def step(v, m, cap=s["cap"]):
            v = {k: x for k, x in v.items() if k != "d"}
            if cap:
                v["d"] = m
            return v

        c.op(out, step=step, note=f"glyph {x}")
    return n


def vblank(c):
    """Once-per-frame receive-and-draw. Both paths take the same cycles."""
    c.spi_const("cs_uart_n", uart_cmd(9, 1), 8)            # RXLVL
    c.spi_read("cs_uart_n", "n", 8)
    c.op({}, step=lambda v, m: ({}, "nochar") if v["n"] == 0 else {}, note="any?")
    start = len(c.ins)
    c.spi_const("cs_uart_n", uart_cmd(0, 1), 8)            # RHR -> c
    c.spi_read("cs_uart_n", "c", 8)
    c.spi_const("cs_sram_n", (0x02 << 24) | SCRATCH, 32)   # c -> scratch
    c.spi_var("cs_sram_n", "c", 8, keep=False)
    c.op({})
    c.spi_const("cs_sram_n", (0x03 << 24) | CURSOR, 32)    # cursor -> vars
    c.op({"cs_sram_n": 0})                                 # latency
    for i in range(11):
        last = i == 10

        def step(v, m, i=i):
            if i < 6:
                v = {"col": (0 if i == 0 else v["col"]) << 1 | m}
                if i == 5 and v["col"] >= COLS:
                    v["col"] = 0
            else:
                v = {**v, "row": (0 if i == 6 else v["row"]) << 1 | m}
                if i == 10 and v["row"] >= TROWS:
                    v["row"] = 0
            return v
        c.op({} if last else {"cs_sram_n": 0}, step=step, note=f"cursor bit {i}")
    glyph(c)

    def adv(v, m):
        col, row = v["col"] + 1, v["row"]
        if col == COLS:
            col, row = 0, (row + 1) % TROWS
        return {"cur": col << 10 | row << 5}
    c.op({}, step=adv, note="advance")
    c.spi_const("cs_sram_n", (0x02 << 24) | CURSOR, 32)
    c.spi_var("cs_sram_n", "cur", 16, keep=False)
    c.op({}, jump="after")
    n = len(c.ins) - start
    c.label("nochar")
    c.idle(n - 1)
    c.op({}, jump="after")
    c.label("after")


def build():
    c = wasm.Code()
    c.op({}, note="reset")
    c.idle(4)
    uart_write(c, 3, 0x80)                 # LCR: divisor latch
    uart_write(c, 0, DIVISOR & 0xFF)
    uart_write(c, 1, DIVISOR >> 8)
    uart_write(c, 3, 0x03)                 # 8N1
    uart_write(c, 2, 0x07)                 # FIFOs on, reset
    c.spi_const("cs_sram_n", ((0x02 << 24) | CURSOR) << 16, 48)   # cursor = 0,0
    c.op({}, jump="frame")
    c.label("frame")
    f0 = len(c.ins)
    vblank(c)
    used = len(c.ins) - f0 - (c.labels["after"] - c.labels["nochar"])
    blank = TOP * wasm.LINE
    assert used < blank, used
    c.idle(blank - used)
    for line in range(TOP, wasm.LINES):
        c.idle(wasm.HSYNC)
        addr = FB + (line - TOP) * PITCH
        c.spi_const("cs_sram_n", (0x03 << 24) | addr, 32)
        c.idle(BYTES * 8, cs_sram_n=0)
        c.idle(wasm.LINE - wasm.HSYNC - 32 - BYTES * 8 - 1)
        c.op({}, jump="frame" if line == wasm.LINES - 1 else None)
    return c


def font_hex(path):
    g = glyphs()
    mem = bytearray(b"\xff" * (256 * 64))
    for ch in range(256):
        for r in range(8):
            mem[ch * 64 + GLYPH_OFS + GLYPH_STRIDE * r] = g.get(ch, [0] * 8)[r]
    pathlib.Path(path).write_text("".join(f"{b:02x}\n" for b in mem))


if __name__ == "__main__":
    out = pathlib.Path(__file__).parent / "build"
    out.mkdir(exist_ok=True)
    a = build().assemble()
    a.write(out / "vt")
    font_hex(out / "font.hex")
    print(len(a), "states")
