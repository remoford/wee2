"""VT100 parser as a flash table: (state, byte) -> SRAM writes.

Each entry (32 bytes at enc(state) | byte << 8) holds three SRAM write
commands: the next state into the parser record PR, an absolute cursor into
REC (or scratch), and the action byte into REC+1 for the draw lookup.
States live where draw-table cells would exceed the screen (A23..A16 >= 0xB1).

Handled: printable, CR, LF, BS; ESC [ row ; col H|f (1-based, clamped);
ESC [ A/B/C/D (one step, count ignored); other CSI finals ignored.
"""
from vt import COLS, TROWS, REC, SCRATCH, PR, WR

GROUND, ESC, IGN = "G", "E", "I"
NOP, CUU, CUD, CUF, CUB, CR, LF = 0x00, 0x01, 0x02, 0x03, 0x08, 0x0D, 0x0A
STATES = [GROUND, ESC, IGN] + [("R", v) for v in range(31)] + \
         [("C", r, v) for r in range(TROWS) for v in range(10)]
INDEX = {s: i for i, s in enumerate(STATES)}
assert len(STATES) <= 79 * 8


def enc(s):
    i = INDEX[s]
    return 0xB1 + i // 8, (i % 8) << 5


def step(s, b):
    """-> (next state, action, absolute cell or None)."""
    final = 0x40 <= b <= 0x7E
    if s == GROUND:
        if b == 0x1B:
            return ESC, NOP, None
        return GROUND, b if (0x20 <= b < 0x7F or b in (CR, LF, CUB)) else NOP, None
    if s == ESC:
        return (("R", 0), NOP, None) if b == 0x5B else (GROUND, NOP, None)
    if s == IGN:
        return (GROUND if final else IGN), NOP, None
    if s[0] == "R":
        v = s[1]
        row = min(max(v, 1), TROWS) - 1
        if 0x30 <= b <= 0x39:
            return ("R", min(10 * v + b - 0x30, 30)), NOP, None
        if b == 0x3B:
            return ("C", row, 0), NOP, None
        if b in (0x48, 0x66):
            return GROUND, NOP, row * COLS
        act = {0x41: CUU, 0x42: CUD, 0x43: CUF, 0x44: CUB}.get(b)
        if act is not None:
            return GROUND, act, None
        return (GROUND if final else IGN), NOP, None
    _, row, v = s
    if 0x30 <= b <= 0x39:
        d = b - 0x30
        if v == 0:
            return ("C", row, d), NOP, None
        col = min(10 * v + d, COLS)
        return IGN, NOP, row * COLS + col - 1     # written now; final ignored
    if b in (0x48, 0x66):
        return GROUND, NOP, row * COLS + max(v, 1) - 1
    return (GROUND if final else IGN), NOP, None


def fill(mem):
    for s in STATES:
        s0, s2 = enc(s)
        for b in range(128):
            n, act, cell = step(s, b)
            n0, n2 = enc(n)
            a = s0 << 16 | b << 8 | s2
            e = bytearray(b"\xff" * 32)
            e[0:7] = bytes([WR, PR >> 16, PR >> 8 & 0xFF, PR & 0xFF, n0, 0, n2])
            if cell is None:
                e[8:15] = bytes([WR, SCRATCH >> 16, SCRATCH >> 8 & 0xFF, SCRATCH & 0xFF, 0, 0, 0])
            else:
                e[8:15] = bytes([WR, REC >> 16, REC >> 8 & 0xFF, REC & 0xFF, cell >> 3, act, (cell & 7) << 5])
            e[16:21] = bytes([WR, REC >> 16, REC >> 8 & 0xFF, (REC + 1) & 0xFF, act])
            mem[a:a + 32] = e
