"""VT terminal: receive and draw through flash lookup tables.

Frame = TOP blank lines (vertical blanking) + 240 scanout lines. In blanking
the program runs K identical character slots. A slot polls UART channel B's
RX level; with a byte waiting it

  1. reads RHR and streams it straight into SRAM byte REC+1 (the character
     field of the cursor record), and
  2. draws it in two halves. Each half reads the 3-byte record from SRAM and
     relays its bits onto mosi as the address of a flash READ. The flash entry
     there is a ready-made stream of SRAM WRITE commands (glyph rows already
     placed at that cell; the second half also rewrites the record with the
     next cursor), which is relayed back onto mosi with the SRAM selected.

The state machine holds no cursor or character: every slot is the same fixed
sequence, so the slots unroll cheaply. CR, LF and BS are just entries whose
writes go to scratch and whose next cursor differs. No scrolling yet.

Record (SRAM REC..REC+2) and the flash address it becomes:
  R0 = cell[10:3]          -> A23..A16
  R1 = character           -> A15 is replaced by the half bit, A14..A8 = ch[6:0]
  R2 = cell[2:0] << 5      -> A7..A5; A4..A0 = 0 (entry offset)
cell = row * COLS + col. Entry = 32 bytes.

Relay: a bit the device drives in cycle x is captured at x+1 and is on mosi
at x+2 (an instruction cannot echo miso in its own cycle).
"""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / "scripts"))
import wasm
from font import glyphs
import parser

TOP, BYTES, PITCH, FB = 22, 47, 64, 0x4000
COLS, TROWS = 47, 30
REC, SCRATCH, PR = 0x000200, 0x000300, 0x00020A
# PR+1 doubles as the channel B RHR read command (its address bits 9..2 are
# 0x82), so PR cannot be 64-aligned: the byte before it holds flash READ (03h)
# and the parser lookup streams it too (prefixed lookup).
DIVISOR = 93                       # 14.31818 MHz / 16 / 93 = 9622 baud
CH = 1                             # channel B: MAX3232 -> DB9 (J1)
UART_RXLVL, UART_RHR = 0xC8 | CH << 1, 0x80 | CH << 1  # R | A<<3 | CH<<1
WR, RD = 0x02, 0x03
CMD_GAP = 6                        # bytes per SRAM write in an entry (5 + pad)


def entry_bytes(cell, ch, half, font):
    """The 32-byte flash entry: SRAM write commands, each 5 bytes + 1 pad."""
    row, col = divmod(cell, COLS)
    printable = 0x20 <= ch < 0x7F
    out = bytearray()
    for r in range(4 * half, 4 * half + 4):
        a = FB + (row * 8 + r) * PITCH + col if printable else SCRATCH
        g = font.get(ch, [0] * 8)[r] if printable else 0
        out += bytes([WR, a >> 16 & 0xFF, a >> 8 & 0xFF, a & 0xFF, g, 0])
    if half:
        if printable:
            col += 1
            if col == COLS:
                col, row = 0, (row + 1) % TROWS
        elif ch == 0x0D:
            col = 0
        elif ch == 0x0A:
            row = (row + 1) % TROWS
        elif ch == 0x08:
            col = max(col - 1, 0)
        elif ch == 0x01:
            row = max(row - 1, 0)
        elif ch == 0x02:
            row = min(row + 1, TROWS - 1)
        elif ch == 0x03:
            col = min(col + 1, COLS - 1)
        n = row * COLS + col
        out += bytes([WR, REC >> 16, REC >> 8 & 0xFF, REC & 0xFF, n >> 3, 0, (n & 7) << 5])
    assert len(out) <= 32
    return out + b"\xff" * (32 - len(out))


def flash_image():
    font = glyphs()
    mem = bytearray(b"\xff" * (1 << 24))
    parser.fill(mem)
    for cell in range(COLS * TROWS):
        for ch in range(128):
            for half in range(2):
                a = (cell >> 3) << 16 | half << 15 | ch << 8 | (cell & 7) << 5
                mem[a:a + 32] = entry_bytes(cell, ch, half, font)
    return mem


class Sched:
    """Cycle-by-cycle plan: selects, mosi (bit or 'd' relay), capture."""

    def __init__(self):
        self.c = {}

    def at(self, x):
        return self.c.setdefault(x, {"cs": set(), "mosi": None, "cap": False})

    def send(self, x0, cs, value, nbits):
        for i in range(nbits):
            s = self.at(x0 + i)
            s["cs"].add(cs)
            self.put(s, (value >> (nbits - 1 - i)) & 1, x0 + i)

    def put(self, s, bit, x):
        assert s["mosi"] in (None, bit), f"mosi conflict at {x}"
        s["mosi"] = bit

    def select(self, x0, x1, cs):
        for x in range(x0, x1):
            self.at(x)["cs"].add(cs)

    def relay(self, x0, n):
        """Device drives x0..x0+n-1; those bits are on mosi at x0+2..."""
        for x in range(x0, x0 + n):
            self.at(x + 1)["cap"] = True
            self.put(self.at(x + 2), "d", x + 2)

    def emit(self, code, note):
        for x in range(max(self.c) + 1):
            s = self.at(x)
            mo = s["mosi"]
            if mo == "d":
                out = lambda v, s=s: {**{c: 0 for c in s["cs"]}, "mosi": v["d"]}
            else:
                out = {c: 0 for c in s["cs"]}
                if mo is not None:
                    out["mosi"] = mo
            step = (lambda v, m: {"d": m}) if s["cap"] else (lambda v, m: {})
            code.op(out, step=step, note=f"{note} {x}")


def rx_to_record(s):
    """SRAM WRITE REC+1 whose address bits 22..29 double as the RHR read
    command; the UART's byte is relayed in as the data."""
    cmd = WR << 24 | (PR + 1)
    assert (cmd >> 2) & 0xFF == UART_RHR
    s.send(0, "cs_sram_n", cmd, 32)
    s.select(22, 38, "cs_uart_n")      # command 22..29, drives 30..37
    s.relay(30, 8)                     # -> mosi 32..39
    s.select(32, 40, "cs_sram_n")
    return 41


def lookup(s, x0, rec, cmds, half=None, prefixed=False):
    """SRAM READ rec streams 3 record bytes into a flash READ address; the
    flash entry's commands (byte offset, length) are relayed to the SRAM.
    Unprefixed, the read address's low 6 bits double as the top of flash
    command 03h (rec must be 64-aligned). Prefixed, SRAM byte rec-1 holds 03h
    and is relayed as the command (any rec, 8 cycles longer)."""
    if prefixed:
        s.send(x0, "cs_sram_n", RD << 24 | (rec - 1), 32)
        s.select(x0 + 32, x0 + 64, "cs_sram_n")
        f = x0 + 34
    else:
        s.send(x0, "cs_sram_n", RD << 24 | rec, 32)
        assert rec & 0x3F == 0         # bits 26..31 are 0, as flash cmd 03h needs
        s.select(x0 + 32, x0 + 56, "cs_sram_n")
        f = x0 + 26
    used = max(o + n for o, n in cmds)
    s.select(f, f + 32 + 8 * used, "cs_flash_n")
    for i in range(8):
        x = f + i
        if prefixed:
            s.relay(x - 2, 1)
        elif x >= x0 + 32:
            s.put(s.at(x), (RD >> (7 - i)) & 1, x)
    for i in range(24):
        a, x = 23 - i, f + 8 + i
        if a == 15 and half is not None:
            s.put(s.at(x), half, x)
        elif a < 5:
            s.put(s.at(x), 0, x)
        else:
            s.relay(x - 2, 1)
    d0 = f + 32
    for o, n in cmds:
        b0 = d0 + 8 * o
        s.relay(b0, 8 * n)
        s.select(b0 + 2, b0 + 2 + 8 * n, "cs_sram_n")
    return d0 + 8 * used + 3


DRAW0 = [(CMD_GAP * k, 5) for k in range(4)]
DRAW1 = DRAW0 + [(CMD_GAP * 4, 7)]
PARSE = [(0, 7), (8, 7), (16, 5)]


def slot(c, k):
    c.spi_const("cs_uart_n", UART_RXLVL, 8)
    for i in range(8):                 # level bits; op i sees bit i-1
        c.op({"cs_uart_n": 0}, step=(lambda v, m, i=i: {} if i == 0 else {"any": v.get("any", 0) | m}))
    c.op({}, step=lambda v, m: ({}, f"none{k}") if not (v.get("any", 0) | m) else {}, note="any?")
    start = len(c.ins)
    s = Sched()
    x = rx_to_record(s)
    x = lookup(s, x, PR, PARSE, prefixed=True)
    x = lookup(s, x + 1, REC, DRAW0, 0)
    x = lookup(s, x + 1, REC, DRAW1, 1)
    s.emit(c, f"slot{k}")
    c.op({}, jump=f"after{k}")
    n = len(c.ins) - start
    c.label(f"none{k}")
    c.idle(n - 1)
    c.op({}, jump=f"after{k}")
    c.label(f"after{k}")
    return 17 + n


def uart_write(c, reg, val):
    c.spi_const("cs_uart_n", (reg << 3 | CH << 1) << 8 | val, 16)
    c.op({})


def build():
    c = wasm.Code()
    c.op({}, note="reset")
    c.idle(4)
    uart_write(c, 3, 0x80)             # LCR: divisor latch
    uart_write(c, 0, DIVISOR & 0xFF)
    uart_write(c, 1, DIVISOR >> 8)
    uart_write(c, 3, 0x03)             # 8N1
    uart_write(c, 2, 0x07)             # FIFOs on, reset
    uart_write(c, 3, 0xBF)             # LCR=BF: EFR visible
    uart_write(c, 2, 0xD0)             # EFR: auto-CTS, auto-RTS, enhanced
    uart_write(c, 3, 0x03)             # back to 8N1
    uart_write(c, 4, 0x04)             # MCR[2]: TCR/TLR visible
    uart_write(c, 6, 0x4C)             # TCR: halt at 48, resume at 16
    uart_write(c, 4, 0x00)
    c.spi_const("cs_sram_n", (WR << 24 | REC) << 24, 56)   # record = cell 0
    c.op({})
    g = parser.enc(parser.GROUND)
    c.spi_const("cs_sram_n", (WR << 24 | (PR - 1)) << 32 | RD << 24 | g[0] << 16 | g[1], 64)
    c.op({}, jump="frame")
    c.label("frame")
    blank = TOP * wasm.LINE
    used, k = 0, 0
    while True:
        f0 = len(c.ins)
        cost = slot(c, k)
        if used + 2 * cost > blank:
            used += cost
            break
        used += cost
        k += 1
    c.idle(blank - used)
    for line in range(TOP, wasm.LINES):
        c.idle(wasm.HSYNC)
        addr = FB + (line - TOP) * PITCH
        c.spi_const("cs_sram_n", (RD << 24) | addr, 32)
        c.idle(BYTES * 8, cs_sram_n=0)
        c.idle(wasm.LINE - wasm.HSYNC - 32 - BYTES * 8 - 1)
        c.op({}, jump="frame" if line == wasm.LINES - 1 else None)
    print(k + 1, "slots of", cost, "cycles")
    return c


if __name__ == "__main__":
    out = pathlib.Path(__file__).parent / "build"
    out.mkdir(exist_ok=True)
    a = build().assemble()
    a.write(out / "vt")
    mem = flash_image()
    (out / "flash.bin").write_bytes(mem)
    h = mem.hex()
    (out / "flash.hex").write_text("\n".join(h[i:i + 2] for i in range(0, len(h), 2)) + "\n")
    print(len(a), "states")
