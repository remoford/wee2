"""wee2's terminal, mode 1: 64 x 16 characters of X11's 6x10 font.

Stage 1: printable characters, CR, LF, BS, scrolling. (The cursor, escape
sequences and the keyboard come next.)

The video
---------
A line is 456 clocks, 57 bytes (NTSC colour wants 455; there is no colour
here), so the SRAM streams the picture line after line in one READ: the
framebuffer holds each line whole, sync and blanking as zero bytes, the
pixels in bytes 8..55 (clocks 64..447). 16 text rows of 10 lines, physical
row r at FB + 570 r. The picture starts at physical row TOP; the last line
of physical row 15 has a marker bit in its front porch (byte 56, clock 448);
seeing it, the machine ends the READ and starts another at row 0 during the
next line's sync. So rows are stored once, and scrolling is TOP.

Luma is miso itself, ungated: a device driving a 1 during sync spoils the
sync tip, and one driving in a visible line puts dots on the screen. So
every read (SRAM or flash data, UART bytes) happens in lines 3..21, the
vertical blanking interval, between sync pulses (the assembler checks the
sync part); writes (mosi only) may happen anywhere outside the picture.

Drawing
-------
A character cell is 6 pixels: framebuffer byte j holds parts of two
characters, c_lo = 4 (j // 3) + j % 3 and c_lo + 1. To draw the character
at column c, its one or two byte columns are rendered: the SRAM streams the
two characters from the text copy (TEXT, a row every 128 bytes) into a
flash address; the glyph table's entry there (keyed by the two characters
and j % 3) streams the column's 10 pixel bytes, each relayed into an SRAM
WRITE whose command and address the machine sends meanwhile, from the
cursor position it holds in its state.

That position (1024 values) multiplies every instruction it lives in, so
the character slots are a loop (asm.Code.loop): one body, K times a frame,
its iteration count kept in SRAM.

Lookups are "prefixed": an SRAM record [.., 03, a2, a1, a0] streams into
the flash as a READ command and address (some address bits forced by the
machine), and the flash entry streams SRAM WRITE commands back, laid out
so that their bits are clear of sync where they stream.

Flash: 0x000000.. small tables (counter, row clears) where the glyph
table's character codes below 0x20 would be; 0x200000..0x7FFFFF glyphs;
0x800000..0xBFFFFF text writes; 0xC00000..0xFFFFFF cursor moves.
"""
import pathlib, sys
import asm
from asm import Code, Plan, LINE, LINES, FRAME, HSYNC
import font_6_10 as font

COLS, ROWS, CH = 64, 16, 10
LB = LINE // 8                     # 57 bytes a line
PIX0 = 8                           # pixel bytes from 8 (clock 64)
ROWB = CH * LB                     # 570 bytes a text row
P0 = 46                            # the first picture line
K = 4                              # character slots a frame
SLOT = 4 * LINE                    # a slot: 4 lines
SLOT0 = 4                          # slots from line 4
POST = SLOT0 + K * SLOT // LINE    # line 20: after the slots
assert POST <= 20
WR, RD = 0x02, 0x03

# SRAM
FB = 0x0000
TEXT, TPITCH = 0x2800, 128
REC = 0x3000
CUR = REC + 0x00                   # [03 M2 M1 M0] the cursor's move key, then R, C
POS = CUR + 4                      # R, C: read into the state for drawing
TOPB = REC + 0x10                  # the first physical row shown
CLR = REC + 0x18                   # [ACT 03 L2 L1 L0]: a row clear: on?, its key
DONE = REC + 0x1E                  # bit 7: last frame cleared a row
FLAGS = REC + 0x20                 # bit 7: busy (a clear is pending): no input
CNT = REC + 0x28                   # [LAST 03 N2 N1 N0]: the slot loop's counter
SCRATCH = REC + 0x80               # where writes that should do nothing go
MARK = FB + (15 * CH + CH - 1) * LB + 56   # row 15's last line, front porch

# Flash tables
CT_BASE, TC_BASE, FC_BASE, CU_BASE = 0x010000, 0x020000, 0x030000, 0x040000


def mv_addr(r, c, top, kind=0):
    return 0xC00000 | r << 18 | c << 12 | top << 8 | kind << 6


def tw_addr(r, c):
    return 0x800000 | r << 18 | c << 12


def clr_key(row, count):
    return (row * 32 + count) * 64


def ct_addr(n):
    return CT_BASE + n * 64


def f2_addr(lo, hi, ph):
    return (lo & 0x7F) << 16 | (ph >> 1) << 15 | (hi & 0x7F) << 8 | (ph & 1) << 7


# UART (SC16IS762): channel B is the DE-9
CHB = 1
def ureg(reg, read): return (0x80 if read else 0) | reg << 3 | CHB << 1
DIVISOR = 93                       # 14.31818 MHz / 16 / 93 = 9622 baud


def line_addr(r, y):
    return FB + (r * CH + y) * LB


def jcols(c):
    j0, j1 = 6 * c // 8, (6 * c + 5) // 8
    return j0, j1


def clo(j):
    return 4 * (j // 3) + j % 3


# ------------------------------------------------------------- glyphs

def glyph(ch):
    return font.GLYPHS.get(ch, [0] * CH) if 0x20 <= ch < 0x7F else [0] * CH


def pixel_byte(ph, lo, hi, y):
    a, b = glyph(lo)[y], glyph(hi)[y]
    return [(a << 2 | b >> 4), ((a & 0xF) << 4 | b >> 2), ((a & 3) << 6 | b)][ph] & 0xFF


# ------------------------------------------------------- plan helpers

def lookup(p, x0, rec, pre=0, force=None, capture=None):
    """SRAM READ rec: [pre bytes.., 03, a2, a1, a0] -> flash READ a2a1a0 with
    the bits in force replaced ({bit: 0/1/fn(vars)}). capture = (byte, bit,
    var): capture that bit of a pre byte. Returns F, the x of the flash
    entry's first bit."""
    force = force or {}
    n = pre + 4
    p.send(x0, "cs_sram_n", RD << 24 | rec, 32)
    p.sel(x0 + 32, x0 + 32 + 8 * n, "cs_sram_n")
    p.drive(x0 + 32, x0 + 32 + 8 * n)
    if capture:
        byte, bit, var = capture
        p.capture(x0 + 32 + 8 * byte + 7 - bit, var)
    b3 = x0 + 32 + 8 * pre                   # the 03
    for i in range(8):
        p.relay(b3 + i)
    for i in range(24):
        a, x = 23 - i, b3 + 10 + i
        if a in force:
            p.put(x, force[a])
        else:
            p.relay(x - 2)
    F = b3 + 34
    p.sel(b3 + 2, F, "cs_flash_n")
    return F


def tx_layout(F, sizes, extras=None, start=0):
    """Bit offsets from F for SRAM transactions a flash entry streams: each
    tx's bytes clear of sync where they stream (F is a plan x, plans begin
    at a line's start), one SRAM-deselected clock between transactions
    (extras[i]: bits the machine sends after tx i, the SRAM still selected)."""
    extras = extras or [0] * len(sizes)
    offs, cur = [], start
    for n, e in zip(sizes, extras):
        off = cur
        while any((F + off + k) % LINE < HSYNC for k in range(8 * n)):
            off += 1
        offs.append(off)
        cur = off + 8 * n + e + 1
    return offs


def relay_txs(p, F, offs, sizes, extras=None, data=None, when=None):
    """Relay a flash entry's transactions (at offs) into the SRAM; extras[i]
    bits after tx i come from data[i] (an int or fn(vars), or None for 0s).
    when(vars): the SRAM is selected only if true. Returns the x after."""
    extras = extras or [0] * len(sizes)
    data = data or [None] * len(sizes)
    last = 0
    for off, n, e, d in zip(offs, sizes, extras, data):
        p.drive(F + off, F + off + 8 * n)
        for i in range(8 * n):
            p.relay(F + off + i)
        p.sel(F + off + 2, F + off + 2 + 8 * n + e, "cs_sram_n", when)
        if e and d is not None:
            p.send(F + off + 2 + 8 * n, None, d, e)
        last = max(last, F + off + 2 + 8 * n + e)
    p.sel(F, F + max(o + 8 * n for o, n in zip(offs, sizes)), "cs_flash_n")
    return last


def entry_bits(offs, txs):
    """A flash entry: txs = [(addr, data bytes)] at bit offsets."""
    bits = {}
    for off, (addr, data) in zip(offs, txs):
        raw = bytes([WR, addr >> 16 & 0xFF, addr >> 8 & 0xFF, addr & 0xFF]) + bytes(data)
        for i, byte in enumerate(raw):
            for k in range(8):
                bits[off + 8 * i + k] = byte >> (7 - k) & 1
    return bits


def put_entry(flash, base, bits, size):
    buf = bytearray(size)
    for i, b in bits.items():
        assert i < 8 * size, (hex(base), i)
        if b:
            buf[i // 8] |= 0x80 >> (i % 8)
    flash[base:base + size] = buf


def write_cmd(addr):
    return WR << 24 | addr


# --------------------------------------------------------------- the build

MOVE_SIZES = [10, 5, 9, 5]         # CUR block, TOP, CLR, FLAGS
CU_SIZES = [9, 5, 5]               # CLR, FLAGS, DONE


class Term:
    def __init__(self):
        self.c = Code()
        self.flash = bytearray(b"\xff" * (1 << 24))
        self.lay = {}

    # ------------------------------------------------------------ the slot
    def slot(self):
        c = self.c
        p = Plan()
        # A: busy? anything received?
        p.send(2, "cs_sram_n", RD << 24 | FLAGS, 32)
        p.sel(34, 42, "cs_sram_n")
        p.drive(34, 42)
        p.capture(34, "busy")
        p.send(42, "cs_uart_n", ureg(9, True), 8)
        p.sel(50, 58, "cs_uart_n")
        p.drive(50, 58)
        for x in range(50, 58):
            p.capture(x, "lvl")
        p.drop(59, "busy", "lvl")
        p.branch(58, lambda v, m: "idle1" if v.get("busy") or not v.get("lvl") else None)
        # B: the byte; into the text copy at the cursor if printable
        p.send(60, "cs_uart_n", ureg(0, True), 8)
        p.sel(68, 76, "cs_uart_n")
        p.drive(68, 76)
        for x in range(68, 76):
            p.capture(x, "b")
        F = lookup(p, 78, CUR, force={22: 0, 11: 0, 10: 0, 9: 0, 8: 0, 7: 0, 6: 0})
        offs = tx_layout(F, [4], [8])
        self.lay["tw"] = (F, offs)
        printable = lambda v: 0x20 <= v["b"] < 0x7F
        endb = relay_txs(p, F, offs, [4], [8], [lambda v: v["b"]], when=printable)

        def kind(v):
            b = v["b"]
            return 0 if 0x20 <= b < 0x7F else {0x0D: 1, 0x0A: 2, 0x08: 3}.get(b, 4)
        p.set(endb, lambda v, m: {**v, "kind": kind(v)})
        p.alive(endb, "kind")
        p.branch(endb, lambda v, m: "idle2" if v["kind"] == 4 else None)
        p.drop(endb + 1, "b")
        # C: the cursor into the state; the move
        x0 = endb + 1
        p.send(x0, "cs_sram_n", RD << 24 | POS, 32)
        p.sel(x0 + 32, x0 + 48, "cs_sram_n")
        p.drive(x0 + 32, x0 + 48)
        for x in range(x0 + 32, x0 + 48):
            p.capture(x, "pos")
        kb = lambda n: (lambda v: v["kind"] >> n & 1)
        F = lookup(p, x0 + 50, CUR, force={7: kb(1), 6: kb(0)})
        offs = tx_layout(F, MOVE_SIZES)
        self.lay["mv"] = (F, offs)
        endc = relay_txs(p, F, offs, MOVE_SIZES)
        p.branch(endc, lambda v, m: "idle3" if v["kind"] != 0 else None)
        p.drop(endc + 1, "kind")
        # D: render the character's two byte columns
        x0 = endc + 1
        starts = []
        cols = []
        for k in (0, 1):
            while any((x0 + 32 + i) % LINE < HSYNC for i in range(24)):
                x0 += 1
            cols.append(x0)
            starts.append(x0 + 66)
            x0 += 66 + 30 + 41 * 9 + 10 + HSYNC + 8     # room for the column (checked below)
        qs = glyph_offsets(starts)
        self.lay["f2"] = (starts, qs)
        end = 0
        for k, xs in enumerate(cols):
            e = self.column(p, xs, k, qs)
            if k == 0:
                assert e <= cols[1], (e, cols[1])
            end = e
        p.drop(end, "pos")
        ctl = end + 1
        # E: the loop's counter
        F = lookup(p, ctl, CNT, pre=1, capture=(0, 7, "last"))
        offs = tx_layout(F, [9])
        self.lay["ct"] = (F, offs)
        ende = relay_txs(p, F, offs, [9])
        assert ende < SLOT, ende
        p.drop(SLOT - 1, "last")
        p.branch(SLOT - 1, lambda v, m: "slot_exit" if v["last"] else "slot")
        # emit: the main path, the idle paths, the counter
        c.label("slot")
        p.emit(c, "slot", 0, ctl, end_jump="ctl")
        for name, x in (("idle1", 59), ("idle2", endb + 1), ("idle3", endc + 1)):
            c.label(name)
            c.idle(ctl - x - 1, note=name)
            c.op({}, jump="ctl", note=name)
        c.label("ctl")
        p.emit(c, "ctl", ctl, SLOT)
        c.label("slot_end")
        c.loop("slot", "slot_end", SLOT)
        self.ctl = ctl

    def column(self, p, x0, k, qs):
        """Byte column k of the character at vars['pos'] (R << 8 | C)."""
        def jc(v):
            return jcols(v["pos"] & 0x3F)[k]
        def r(v):
            return v["pos"] >> 8 & 0xF
        p.send(x0, "cs_sram_n", lambda v: RD << 24 | (TEXT + r(v) * TPITCH + clo(jc(v)) - 1), 32)
        p.sel(x0 + 32, x0 + 56, "cs_sram_n")
        p.drive(x0 + 32, x0 + 56)
        p.send(x0 + 34, "cs_flash_n", RD, 8)
        for i in range(24):
            a, x = 23 - i, x0 + 42 + i
            if a == 23 or a < 7:
                p.put(x, 0)
            elif a == 15:
                p.put(x, lambda v: (jc(v) % 3) >> 1)
            elif a == 7:
                p.put(x, lambda v: (jc(v) % 3) & 1)
            else:
                p.relay(x - 2)
        F = x0 + 66
        p.sel(x0 + 42, F + qs[-1] + 8, "cs_flash_n")
        for y, q in enumerate(qs):
            p.drive(F + q, F + q + 8)
            for i in range(8):
                p.relay(F + q + i)
            p.send(F + q - 30, "cs_sram_n",
                   lambda v, y=y: write_cmd(line_addr(r(v), y) + PIX0 + jc(v)), 32)
            p.sel(F + q + 2, F + q + 10, "cs_sram_n")
        return F + qs[-1] + 10

    # ------------------------------------------------------------ the frame
    def frame(self):
        c = self.c
        c.label("frame")
        c.idle(2 * LINE, note="vsync")
        # line 2: the slot counter for this frame
        p = Plan()
        n = ct_addr(K)
        p.send(40, "cs_sram_n", write_cmd(CNT), 32)
        p.send(72, "cs_sram_n", (0x80 if K == 1 else 0) << 32 | RD << 24 | n, 40)
        p.emit(c, "cnt", 0, LINE)
        # line 3: last frame cleared a row? Then the clear's next step.
        p = Plan()
        p.send(2, "cs_sram_n", RD << 24 | DONE, 32)
        p.sel(34, 42, "cs_sram_n")
        p.drive(34, 42)
        p.capture(34, "done")
        F = lookup(p, 44, CLR, pre=1, force={a: (CU_BASE >> a) & 1 for a in range(16, 24)})
        offs = tx_layout(F, CU_SIZES)
        self.lay["cu"] = (F, offs)
        relay_txs(p, F, offs, CU_SIZES, when=lambda v: v["done"])
        p.drop(LINE - 1, "done")
        p.emit(c, "cu", 0, LINE)
        # lines 4..: the slots
        self.slot()
        c.label("slot_exit", t=POST * LINE)
        self.post()
        self.picture()
        c.idle(FRAME - (P0 + ROWS * CH) * LINE - 1, note="bottom")
        c.op({}, jump="frame", note="bottom")

    def post(self):
        """Line 20 on: TOP into the state; a pending row clear; READ1."""
        c = self.c
        p = Plan()
        p.send(2, "cs_sram_n", RD << 24 | TOPB, 32)
        p.sel(34, 42, "cs_sram_n")
        p.drive(34, 42)
        for x in range(34, 42):
            p.capture(x, "top")
        act = lambda v: v["act"]
        F = lookup(p, 44, CLR, pre=1, force={a: (TC_BASE >> a) & 1 for a in range(16, 24)},
                   capture=(0, 7, "act"))
        offs = tx_layout(F, [4], [512])
        self.lay["tc"] = (F, offs)
        end = relay_txs(p, F, offs, [4], [512], [int.from_bytes(b" " * 64, "big")], when=act)
        x0 = end + 2
        F = lookup(p, x0, CLR, pre=1, force={a: (FC_BASE >> a) & 1 for a in range(16, 24)})
        offs = tx_layout(F, [4], [8 * (ROWB - 1)])
        self.lay["fc"] = (F, offs)
        end = relay_txs(p, F, offs, [4], [8 * (ROWB - 1)], when=act)
        p.send(end + 2, "cs_sram_n", write_cmd(DONE) << 8 | 0x80, 40, when=act)
        p.drop(end + 42, "act")
        r1 = (P0 - POST - 1) * LINE + LINE - 32
        assert end + 42 < r1
        p.send(r1, "cs_sram_n", lambda v: RD << 24 | (FB + (v["top"] & 0xF) * ROWB), 32)
        p.drop(r1 + 32, "top")
        p.emit(c, "post", 0, r1 + 32)

    def picture(self):
        c = self.c
        n = ROWS * CH
        for i in range(n):
            x0 = 0 if i == 0 else 32
            if i > 0:
                c.label(f"j{i}")
            last = i == n - 1
            for x in range(x0, LINE if last else 450):
                br = None
                if x == 449 and not last:
                    br = (lambda i: lambda v, m: f"w{i}" if m else None)(i)
                c.op({"cs_sram_n": 0}, step=(lambda br: (lambda v, m: ({}, br(v, m)) if br and br(v, m) else {}))(br),
                     note=f"pic{i}")
            if last:
                break
            # no marker: keep streaming into the next line
            for x in range(450, LINE + 32):
                c.op({"cs_sram_n": 0}, note=f"pic{i}")
            c.ins[-1].jump = f"j{i + 1}"
            # the marker: row 15 ended; READ row 0 from byte 4 during the sync
            c.label(f"w{i}")
            for x in range(450, LINE):
                c.op({}, note=f"wrap{i}")
            cmd = RD << 24 | (FB + 4)
            for b in range(32):
                c.op({"cs_sram_n": 0, "mosi": cmd >> (31 - b) & 1}, note=f"wrap{i}")
            c.ins[-1].jump = f"j{i + 1}"

    # ------------------------------------------------------------ boot
    def boot(self):
        c = self.c
        c.op({}, note="reset")
        c.idle(4)

        def uart(reg, val):
            cmd = ureg(reg, False) << 8 | val
            for b in range(16):
                c.op({"cs_uart_n": 0, "mosi": cmd >> (15 - b) & 1}, note="uart init")
            c.idle(2)

        for reg, val in [(3, 0x80), (0, DIVISOR & 0xFF), (1, DIVISOR >> 8), (3, 0x03), (2, 0x07),
                         (3, 0xBF), (2, 0xD0), (3, 0x03), (4, 0x04), (6, 0x4C), (4, 0x00)]:
            uart(reg, val)

        def sram(addr, data):
            bits = write_cmd(addr) << (8 * len(data)) | int.from_bytes(bytes(data), "big")
            nb = 32 + 8 * len(data)
            for b in range(nb):
                c.op({"cs_sram_n": 0, "mosi": bits >> (nb - 1 - b) & 1}, note="boot")
            c.idle(1)

        m = mv_addr(0, 0, 0)
        sram(CUR, [RD, m >> 16 & 0xFF, m >> 8 & 0xFF, m & 0xFF, 0, 0])
        sram(TOPB, [0])
        l = clr_key(0, ROWS)
        sram(CLR, [0x80, RD, 0, l >> 8 & 0xFF, l & 0xFF])     # clear all 16 rows
        sram(DONE, [0])
        sram(FLAGS, [0x80])
        for r in range(ROWS):
            sram(line_addr(r, CH - 1) + 56, [0x80 if r == 15 else 0])
        c.op({}, jump="frame", note="boot")

    # ------------------------------------------------------------ tables
    def tables(self):
        fl = self.flash
        # glyphs
        starts, qs = self.lay["f2"]
        for lo in range(0x20, 0x80):
            for hi in range(0x20, 0x80):
                for ph in range(3):
                    buf = bytearray(128)
                    for y, q in enumerate(qs):
                        v = pixel_byte(ph, lo, hi, y)
                        for k in range(8):
                            if v >> (7 - k) & 1:
                                buf[(q + k) // 8] |= 0x80 >> ((q + k) % 8)
                    a = f2_addr(lo, hi, ph)
                    fl[a:a + 128] = buf
        # text writes
        F, offs = self.lay["tw"]
        for r in range(ROWS):
            for c in range(COLS):
                put_entry(fl, tw_addr(r, c), entry_bits(offs, [(TEXT + r * TPITCH + c, [])]), 64)
        # cursor moves
        F, offs = self.lay["mv"]
        for r in range(ROWS):
            for c in range(COLS):
                for top in range(ROWS):
                    for kind in range(4):
                        put_entry(fl, mv_addr(r, c, top, kind), entry_bits(offs, move(r, c, top, kind)), 64)
        # the slot counter
        F, offs = self.lay["ct"]
        for n in range(1, K + 1):
            m = ct_addr(n - 1)
            nxt = [0x80 if n - 1 == 1 else 0, RD, m >> 16 & 0xFF, m >> 8 & 0xFF, m & 0xFF]
            put_entry(fl, ct_addr(n), entry_bits(offs, [(CNT, nxt)]), 64)
        # row clears
        for row in range(ROWS):
            for count in range(1, ROWS + 1):
                key = clr_key(row, count)
                F, offs = self.lay["tc"]
                put_entry(fl, TC_BASE + key, entry_bits(offs, [(TEXT + row * TPITCH, [])]), 64)
                F, offs = self.lay["fc"]
                put_entry(fl, FC_BASE + key, entry_bits(offs, [(FB + row * ROWB, [])]), 64)
                F, offs = self.lay["cu"]
                n2 = count - 1
                l = clr_key((row + 1) % ROWS, n2)
                busy = 0x80 if n2 else 0
                put_entry(fl, CU_BASE + key, entry_bits(offs, [
                    (CLR, [busy, RD, 0, l >> 8 & 0xFF, l & 0xFF]),
                    (FLAGS, [busy]), (DONE, [0])]), 64)

    def build(self):
        self.boot()
        self.frame()
        a = self.c.assemble()
        self.tables()
        return a


def move(r, c, top, kind):
    """The cursor move entry: kind 0 printable (advance, wrap), 1 CR, 2 LF,
    3 BS. Moving down from the bottom row scrolls: TOP + 1, the cursor to
    the row that scrolled off (now the bottom), which is cleared."""
    bottom = (top + ROWS - 1) % ROWS
    down = False
    if kind == 0:
        c += 1
        if c == COLS:
            c, down = 0, True
    elif kind == 1:
        c = 0
    elif kind == 2:
        down = True
    elif kind == 3:
        c = max(c - 1, 0)
    scroll = down and r == bottom
    if down:
        r = top if scroll else (r + 1) % ROWS
    ntop = (top + 1) % ROWS if scroll else top
    m = mv_addr(r, c, ntop)
    l = clr_key(top, 1)
    return [
        (CUR, [RD, m >> 16 & 0xFF, m >> 8 & 0xFF, m & 0xFF, r, c]),
        (TOPB if scroll else SCRATCH, [ntop]),
        (CLR if scroll else SCRATCH, [0x80, RD, 0, l >> 8 & 0xFF, l & 0xFF]),
        (FLAGS if scroll else SCRATCH, [0x80]),
    ]


def glyph_offsets(starts):
    """Bit offsets q_y (y = 0..9) of the pixel bytes in a glyph entry, clear
    of sync for every column start in starts (plan x of the entry's first
    bit): 41 bits apart at least (an SRAM WRITE, then one deselected clock),
    the first at 30 or later (the first WRITE's command after the address)."""
    def clear(q):
        return all(((s + q + i) % LINE) >= HSYNC for s in starts for i in range(8))
    qs, q = [], 30
    for y in range(CH):
        while not clear(q):
            q += 1
        qs.append(q)
        q += 41
    assert qs[-1] + 8 <= 128 * 8
    return qs


def build(out):
    t = Term()
    a = t.build()
    out.mkdir(exist_ok=True)
    a.write(out / "term")
    (out / "flash.bin").write_bytes(t.flash)
    print(len(a), "states;", "slot loop", K, "x", SLOT, "clocks; counter at", t.ctl)
    return t, a


if __name__ == "__main__":
    build(pathlib.Path(__file__).parent / "build")
