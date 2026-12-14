"""VT terminal: receive, parse, draw and scroll through flash lookup tables.

Video. A line is 456 clocks (57 bytes; NTSC wants 455, 0.2% off is fine for
monochrome). The 240 physical lines are a ring in SRAM, FB + y*57, with
pixels in bytes 8..54. Scanout is one continuous SRAM read per frame,
started at the end of vertical blanking at line s = 8 * top. The blank tail
of physical line 239 holds a marker bit (byte 55, bit 7); seeing it, the
program reissues the read at line 0 during horizontal blanking. Scrolling is
moving s: no data moves.

Vertical blanking runs K identical character slots, then an end block.
A slot polls UART channel B; with a byte waiting (and no scroll yet this
frame) it

  1. streams RHR into the parser record (PR+1), and looks up (state, byte)
     in flash: SRAM writes of the next state, an absolute cursor if any, and
     an action byte into the cursor record REC+1;
  2. draws the action in two halves: REC is relayed as a flash address whose
     entry is SRAM writes of the glyph rows at that cell, then the next
     cursor and its move flags;
  3. reads back [B, REC] and decides: LF/wrap off the bottom scrolls
     (B += 1, rest of the frame's slots skipped); up off the top, down off
     the bottom and absolute positions are corrected by a fix lookup whose
     address carries B (from the state machine) and REC's row.

The end block reads B, clears the new bottom row if this frame scrolled,
and starts scanout at top = B + 1.

Records (SRAM) and the flash addresses they become:
  B   (REC-1) = bottom row (0..29)
  REC         = R0 R1 R2
    R0 = row << 3 | col >> 3    -> A23..A16
    R1 = character / action     -> A14..A8 (A15 = half, from the program)
    R2 = (col & 7) << 5 | flags -> A7..A5 (A4..A0 = 0, from the program)
  draw entry:   R0 | half | ch | col&7
  fix entry:    R0 | b4 001 b3..b0 | kind     (ch slots 0x10..0x1F are unused)
  parser entry: P0 | byte | P2  with P0 a value R0 never takes (col >> 3 = 6, 7
                or row >= 30)
Rows in REC are physical (ring) rows, except right after an absolute move,
which the fix lookup converts.

Relay: a bit the device drives in cycle x is captured at x+1 and is on mosi
at x+2 (an instruction cannot echo miso in its own cycle).
"""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / "scripts"))
import wasm
from font import glyphs
import parser

LINE = 456
wasm.LINE, wasm.FRAME = LINE, LINE * wasm.LINES
TOP, LBYTES, PIX0, FB = 22, 57, 8, 0x4000
COLS, TROWS, SLINES = 47, 30, 240
MARK = FB + (SLINES - 1) * LBYTES + 55          # wrap marker byte (0x80)
REC, SCRATCH, PR = 0x000200, 0x000300, 0x00020A
BSAVE = REC - 1
# PR+1 doubles as the channel B RHR read command (its address bits 9..2 are
# 0x82), so PR cannot be 64-aligned: the byte before it holds flash READ (03h)
# and the parser lookup streams it too (prefixed lookup).
DIVISOR = 93                       # 14.31818 MHz / 16 / 93 = 9622 baud
CH = 1                             # channel B: MAX3232 -> DB9 (J1)
UART_RXLVL, UART_RHR = 0xC8 | CH << 1, 0x80 | CH << 1  # R | A<<3 | CH<<1
WR, RD = 0x02, 0x03
CMD_GAP = 6                        # bytes per SRAM write in an entry (5 + pad)
# actions (parser output, draw-table characters)
NOP, CUU, CUD, CUF, ABS, CUB, LF, CR = 0x00, 0x01, 0x02, 0x03, 0x04, 0x08, 0x0A, 0x0D
# move flags in R2
F_DOWN, F_ABS, F_UP, F_DCL = 1, 2, 4, 8
# fix kinds
K_ABS, K_UPC, K_DNC = 1, 2, 3
FIX_CH = range(0x10, 0x20)
FREE_R0 = [r * 8 + c for r in range(TROWS) for c in (6, 7)] + list(range(TROWS * 8, 256))


def line_addr(y):
    return FB + y * LBYTES


def r0(row, col):
    return row << 3 | col >> 3


def entry_bytes(row, col, ch, half, font):
    """The 32-byte draw entry: SRAM write commands, each 5 bytes + 1 pad."""
    printable = 0x20 <= ch < 0x7F
    out = bytearray()
    for r in range(4 * half, 4 * half + 4):
        a = line_addr(row * 8 + r) + PIX0 + col if printable else SCRATCH
        g = font.get(ch, [0] * 8)[r] if printable else 0
        out += bytes([WR, a >> 16 & 0xFF, a >> 8 & 0xFF, a & 0xFF, g, 0])
    if half:
        fl = 0
        if printable:
            col += 1
            if col == COLS:
                col, row, fl = 0, (row + 1) % TROWS, F_DOWN
        elif ch == CR:
            col = 0
        elif ch == LF:
            row, fl = (row + 1) % TROWS, F_DOWN
        elif ch == CUB:
            col = max(col - 1, 0)
        elif ch == CUU:
            row, fl = (row - 1) % TROWS, F_UP
        elif ch == CUD:
            row, fl = (row + 1) % TROWS, F_DCL
        elif ch == CUF:
            col = min(col + 1, COLS - 1)
        elif ch == ABS:
            fl = F_ABS
        out += bytes([WR, REC >> 16, REC >> 8 & 0xFF, REC & 0xFF,
                      r0(row, col), 0, (col & 7) << 5 | fl])
    assert len(out) <= 32
    return out + b"\xff" * (32 - len(out))


def fix_addr(R0, b, kind):
    return R0 << 16 | (b >> 4) << 15 | 1 << 12 | (b & 15) << 8 | kind << 5


def fix_entry(R0, b, kind):
    row, colhi = R0 >> 3, R0 & 7
    top = (b + 1) % TROWS
    row = {K_ABS: (row + top) % TROWS, K_UPC: top, K_DNC: b}[kind]
    e = bytes([WR, REC >> 16, REC >> 8 & 0xFF, REC & 0xFF, row << 3 | colhi])
    return e + b"\xff" * (32 - len(e))


def flash_image():
    font = glyphs()
    mem = bytearray(b"\xff" * (1 << 24))
    parser.fill(mem)
    for row in range(TROWS):
        for col in range(COLS):
            for ch in range(128):
                if ch in FIX_CH:
                    continue
                for half in range(2):
                    a = r0(row, col) << 16 | half << 15 | ch << 8 | (col & 7) << 5
                    mem[a:a + 32] = entry_bytes(row, col, ch, half, font)
    for row in range(TROWS):
        for colhi in range(6):
            for b in range(TROWS):
                for kind in (K_ABS, K_UPC, K_DNC):
                    a = fix_addr(row << 3 | colhi, b, kind)
                    assert mem[a] == 0xFF
                    mem[a:a + 32] = fix_entry(row << 3 | colhi, b, kind)
    return mem


def keep(*names):
    return lambda v: {k: v[k] for k in names if k in v}


class Sched:
    """Cycle-by-cycle plan: selects, mosi (bit, 'd' relay or fn(vars)), capture."""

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
        assert s["mosi"] is None or s["mosi"] is bit or s["mosi"] == bit, f"mosi conflict at {x}"
        s["mosi"] = bit

    def select(self, x0, x1, cs):
        for x in range(x0, x1):
            self.at(x)["cs"].add(cs)

    def relay(self, x0, n):
        """Device drives x0..x0+n-1; those bits are on mosi at x0+2..."""
        for x in range(x0, x0 + n):
            self.at(x + 1)["cap"] = True
            self.put(self.at(x + 2), "d", x + 2)

    def __len__(self):
        return max(self.c) + 1

    def emit(self, code, note, kept=()):
        kv = keep(*kept)
        for x in range(len(self)):
            s = self.at(x)
            mo, sel = s["mosi"], {c: 0 for c in s["cs"]}
            if mo == "d":
                out = lambda v, sel=sel: {**sel, "mosi": v["d"]}
            elif callable(mo):
                out = lambda v, sel=sel, f=mo: {**sel, "mosi": f(v)}
            else:
                out = dict(sel)
                if mo is not None:
                    out["mosi"] = mo
            if s["cap"]:
                step = lambda v, m: {**kv(v), "d": m}
            else:
                step = lambda v, m: kv(v)
            code.op(out, step=step, note=f"{note} {x}")


def rx_to_record(s):
    """SRAM WRITE PR+1 whose address bits 22..29 double as the RHR read
    command; the UART's byte is relayed in as the data."""
    cmd = WR << 24 | (PR + 1)
    assert (cmd >> 2) & 0xFF == UART_RHR
    s.send(0, "cs_sram_n", cmd, 32)
    s.select(22, 38, "cs_uart_n")      # command 22..29, drives 30..37
    s.relay(30, 8)                     # -> mosi 32..39
    s.select(32, 40, "cs_sram_n")
    return 41


def lookup(s, x0, rec, cmds, force=None, prefixed=False):
    """SRAM READ rec streams 3 record bytes into a flash READ address; the
    flash entry's commands (byte offset, length) are relayed to the SRAM.
    force maps address bits to constants or fn(vars) that replace the
    record's bits (A4..A0 are always 0). Unprefixed, the read address's low
    6 bits double as the top of flash command 03h (rec must be 64-aligned).
    Prefixed, SRAM byte rec-1 holds 03h and is relayed as the command."""
    force = {**{a: 0 for a in range(5)}, **(force or {})}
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
        if a in force:
            s.put(s.at(x), force[a], x)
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
FIX = [(0, 5)]


def bbit(n):
    return lambda v: (v["b"] >> n) & 1


def fix_sched(kind):
    s = Sched()
    force = {15: bbit(4), 14: 0, 13: 0, 12: 1, 11: bbit(3), 10: bbit(2), 9: bbit(1), 8: bbit(0),
             7: kind >> 2 & 1, 6: kind >> 1 & 1, 5: kind & 1}
    lookup(s, 0, REC, FIX, force)
    return s


def spi_fn(c, cs, fn, nbits, last_step=None):
    """Send fn(vars) (nbits, MSB first) with cs low."""
    for i in range(nbits - 1, -1, -1):
        c.op(lambda v, i=i: {cs: 0, "mosi": (fn(v) >> i) & 1},
             step=last_step if i == 0 else None)


def decide(c, k):
    """Read [B, R0, R1, R2]; leave vars {b, kd} and jump to the kind's branch.
    Data bit i is seen by the op after the one in which it is driven."""
    c.spi_const("cs_sram_n", RD << 24 | BSAVE, 32)

    def step(v, m, i):
        v = dict(v)
        if 3 <= i <= 7:
            v["b"] = (v.get("b", 0) << 1) | m
        elif 8 <= i <= 12:
            n = 12 - i
            top = (v["b"] + 1) % TROWS
            v["eT"] = v.get("eT", 1) & (m == (top >> n & 1))
            v["eB"] = v.get("eB", 1) & (m == (v["b"] >> n & 1))
        elif i == 28 and m and v["eT"]:
            v["kd"] = K_DNC
        elif i == 29 and m and v["eB"]:
            v["kd"] = K_UPC
        elif i == 30 and m:
            v["kd"] = K_ABS
        elif i == 31:
            kd = 4 if (m and v["eT"]) else v.get("kd", 0)
            return {"b": v["b"]}, f"k{k}_{kd}"
        return v

    for j in range(33):
        o = {"cs_sram_n": 0} if j < 32 else {}
        c.op(o, step=None if j == 0 else (lambda v, m, i=j - 1: step(v, m, i)), note=f"decide{k}")
    return 32 + 33


def branches(c, k):
    """Kinds 0 (none), 1..3 (fix), 4 (scroll); all the same length."""
    fixes = {kd: fix_sched(kd) for kd in (K_ABS, K_UPC, K_DNC)}
    L = max(max(len(s) for s in fixes.values()), 41) + 1
    for kd in range(5):
        c.label(f"k{k}_{kd}")
        n = 0
        if kd in fixes:
            fixes[kd].emit(c, f"fix{k}", kept=("b",))
            n = len(fixes[kd])
            last = lambda v, m: {}
        elif kd == 4:
            c.spi_const("cs_sram_n", WR << 24 | BSAVE, 32)
            spi_fn(c, "cs_sram_n", lambda v: (v["b"] + 1) % TROWS, 8)
            n = 40
            last = lambda v, m: {"sk": 1}
        else:
            last = lambda v, m: {}
        c.idle(L - 1 - n)
        c.op({}, step=last, jump=f"after{k}")
    return L


def slot(c, k):
    c.spi_const("cs_uart_n", UART_RXLVL, 8)
    sk = keep("sk")
    for i in range(8):                 # level bits; op i sees bit i-1
        c.op({"cs_uart_n": 0}, step=(lambda v, m, i=i: sk(v) if i == 0 else {**sk(v), "any": v.get("any", 0) | m}))
    c.op({}, step=lambda v, m: (sk(v), f"none{k}") if v.get("sk") or not (v.get("any", 0) | m) else {},
         note="any?")
    s = Sched()
    x = rx_to_record(s)
    x = lookup(s, x, PR, PARSE, prefixed=True)
    x = lookup(s, x + 1, REC, DRAW0, {15: 0})
    x = lookup(s, x + 1, REC, DRAW1, {15: 1})
    s.emit(c, f"slot{k}")
    n = len(s) + decide(c, k) + branches(c, k)
    c.label(f"none{k}")
    c.idle(n - 1)
    c.op({}, jump=f"after{k}")
    c.label(f"after{k}")
    return 17 + n


CLEAR = 8 * (32 + COLS * 8 + 1)


def end_block(c):
    """Read B, clear row B if this frame scrolled, start scanout at top."""
    c.spi_const("cs_sram_n", RD << 24 | BSAVE, 32)
    sk = keep("sk")
    for j in range(9):
        o = {"cs_sram_n": 0} if j < 8 else {}
        if j < 4:
            st = None
        elif j < 8:
            st = lambda v, m: {**v, "b": (v.get("b", 0) << 1) | m}
        else:
            st = lambda v, m: ({"b": v["b"] << 1 | m}, "clear" if v.get("sk") else "noclear")
        c.op(o, step=st, note="readB")
    c.label("clear")
    for i in range(8):
        spi_fn(c, "cs_sram_n", lambda v, i=i: WR << 24 | line_addr(8 * v["b"] + i) + PIX0, 32)
        c.idle(COLS * 8, cs_sram_n=0, mosi=0)
        c.op({}, jump="startread" if i == 7 else None)
    c.label("noclear")
    c.idle(CLEAR - 1)
    c.op({}, jump="startread")
    c.label("startread")
    spi_fn(c, "cs_sram_n", lambda v: RD << 24 | line_addr(8 * ((v["b"] + 1) % TROWS)), 32,
           last_step=lambda v, m: {})
    return 32 + 9 + CLEAR + 32


def scanout(c):
    """240 lines of one continuous read; at physical line 239 the marker
    (byte 55 bit 7, cycle 440) restarts the read at line 0 byte 3."""
    sel = {"cs_sram_n": 0}
    for y in range(SLINES):
        x0 = 24 if y else 0
        if y:
            c.label(f"line{y}")
        last = y == SLINES - 1
        for x in range(x0, LINE if last else 441):
            c.op(sel, jump="frame" if last and x == LINE - 1 else None)
        if last:
            break
        c.op(sel, step=lambda v, m, y=y: f"wrap{y}" if m else None)       # cycle 441
        for x in range(442, LINE + 24):
            c.op(sel, jump=f"line{y + 1}" if x == LINE + 23 else None)
        c.label(f"wrap{y}")
        c.idle(6)                                                         # 442..447
        c.spi_const("cs_sram_n", RD << 24 | line_addr(0) + 3, 32)         # 448..479
        c.ins[-1].jump = f"line{y + 1}"


def build():
    c = wasm.Code()
    c.op({}, note="reset")
    c.idle(4)
    for reg, val in [(3, 0x80), (0, DIVISOR & 0xFF), (1, DIVISOR >> 8), (3, 0x03), (2, 0x07),
                     (3, 0xBF), (2, 0xD0), (3, 0x03), (4, 0x04), (6, 0x4C), (4, 0x00)]:
        # LCR divisor latch, DLL, DLH, 8N1, FIFOs; EFR auto RTS/CTS; TCR 48/16
        c.spi_const("cs_uart_n", (reg << 3 | CH << 1) << 8 | val, 16)
        c.op({})
    c.spi_const("cs_sram_n", (WR << 24 | BSAVE) << 32 | (TROWS - 1) << 24, 64)   # B, REC
    c.op({})
    c.spi_const("cs_sram_n", (WR << 24 | MARK) << 8 | 0x80, 40)
    c.op({})
    g = parser.enc(parser.GROUND)
    c.spi_const("cs_sram_n", (WR << 24 | (PR - 1)) << 32 | RD << 24 | g[0] << 16 | g[1], 64)
    c.op({}, jump="frame")
    c.label("frame")
    blank = TOP * LINE
    E = 32 + 9 + CLEAR + 32
    used, k = 0, 0
    while True:
        cost = slot(c, k)
        used += cost
        k += 1
        if used + cost + E > blank:
            break
    c.idle(blank - E - used)
    end_block(c)
    scanout(c)
    print(k, "slots of", cost, "cycles")
    return c


if __name__ == "__main__":
    out = pathlib.Path(__file__).parent / "build"
    out.mkdir(exist_ok=True)
    a = build().assemble(frame=wasm.FRAME)
    a.write(out / "vt")
    mem = flash_image()
    (out / "flash.bin").write_bytes(mem)
    h = mem.hex()
    (out / "flash.hex").write_text("\n".join(h[i:i + 2] for i in range(0, len(h), 2)) + "\n")
    print(len(a), "states")
