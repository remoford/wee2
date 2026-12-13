"""Core floorplan and bit permutation for the ribbon-bus layout.

One source of truth for:
  * where the NORs, registers and programmer 595s sit,
  * which register bit carries which net (the permutation), and
  * the drawn ribbons (data A/B, the centre return bus, the 595 taps).

Geometry (board frame, origin at centre, +y up, mm):
  NOR U3/U4 rot 180: address row (pins 1..24) on top, pin p at
      x = Xcol + 5.75 - 0.5(p-1); data row (pins 25..48) below, pin 25+i at
      x = Xcol - 5.75 + 0.5 i.
  Register U5/U6 rot 0: input row (D) on top, pin 48-i at Xcol - 5.75 + 0.5 i;
      output row (Q) below, pin k at Xcol - 5.75 + 0.5 (k-1). Q pin k and
      D pin 49-k are the same bit, so each Q sits under its D.
  So a NOR data pin, the register D below it and that bit's Q share x.
"""

XA, XB = -9.0, 15.0          # column centres (U3/U5, U4/U6)
YN, YR = 4.2, -35.0          # NOR and register centres
NOR_ROW = 9.87               # NOR pin-row offset from centre
REG_ROW = 3.8                # register pin-row offset from centre
PITCH = 0.5                  # NOR / register pin pitch
TRACK = 0.127                # bus track width
VIA_D, VIA_DRILL = 0.6, 0.3
LADDER = 0.52                # via-ladder step (line-to-via clearance 0.49)
CORR_PITCH = 0.5             # corridor line pitch
CORR_CENTRE = 3.0            # corridor centre x (between the columns)
SR_X_OFF = 12.0              # 595 centre offset from its column
SR_Y = (-11.0, -22.43)       # 595 centres (upper, lower)
SR_PIN_DX = 2.74             # 595 pad-column offset from its centre
SR_PITCH = 1.27
SR_VIA_DX = 1.66             # tap via beyond the 595 pad centre (toward the bus)
JOG = (-30.0, -28.5)         # data-ribbon jog band (y range, just above the register)

# SN74LVC16374 pin numbers
Q_PINS = {(1, n): p for n, p in zip(range(1, 9), (2, 3, 5, 6, 8, 9, 11, 12))}
Q_PINS.update({(2, n): p for n, p in zip(range(1, 9), (13, 14, 16, 17, 19, 20, 22, 23))})
D_OF_Q = {q: 49 - q for q in Q_PINS.values()}
Q_NAME = {p: f"P{g}Q{n}" for (g, n), p in Q_PINS.items()}
D_NAME = {49 - p: f"P{g}D{n}" for (g, n), p in Q_PINS.items()}

# SST39VF6401B TSOP48 pin -> function (net names in core.ato)
NOR_ADDR_ROW = {1: "A15", 2: "A14", 3: "A13", 4: "A12", 5: "A11", 6: "A10", 7: "A9", 8: "A8",
                9: "A19", 10: "A20", 11: "nWE", 12: "nRST", 13: "A21", 14: "nWP", 15: "NC_15",
                16: "A18", 17: "A17", 18: "A7", 19: "A6", 20: "A5", 21: "A4", 22: "A3",
                23: "A2", 24: "A1"}
NOR_DQ = {29: 0, 30: 8, 31: 1, 32: 9, 33: 2, 34: 10, 35: 3, 36: 11,
          38: 4, 39: 12, 40: 5, 41: 13, 42: 6, 43: 14, 44: 7, 45: 15}
CONTROL_PINS = {11: "nor_we_n", 12: "vcc", 14: "wp_acc", 15: "nor_ry_by_n"}


def nor_addr_x(col, p): return col + 5.75 - PITCH * (p - 1)
def nor_data_x(col, i): return col - 5.75 + PITCH * i          # pin 25+i
def reg_x(col, i): return col - 5.75 + PITCH * i               # D pin 48-i / Q pin i+1


# ---------------- data ribbons: NOR DQ (by i) -> register D (by i) ----------------
DQ_I = [i for i in range(24) if (25 + i) in NOR_DQ]            # 4..11, 13..20
D_I = sorted(48 - d for d in D_OF_Q.values())                  # 1,2,4,5,7,8,...
RIBBON_A = list(zip(DQ_I, D_I))                                # 16 pairs
MISO_D_I = 1                                                   # U6 1D1 takes miso
RIBBON_B = list(zip(DQ_I[1:], [i for i in D_I if i != MISO_D_I]))
UNPAIRED_B = DQ_I[0]                                           # U4 DQ0: 595 only

# ---------------- return bus ----------------
TOP_SEQ = list(range(1, 25, 2)) + list(range(2, 25, 2))        # drop-via ladder order
TOP_RANK = {p: r for r, p in enumerate(TOP_SEQ)}
ADDR_ROW_PINS = [p for p in range(1, 25) if p not in CONTROL_PINS]
_L = sorted(ADDR_ROW_PINS, key=TOP_RANK.get)
CORRIDOR_TOP = _L[0::2] + _L[1::2]                             # slots 1..20 (NOR address-row pins)
U5_SEQ = [2, 5, 8, 11, 13, 16, 19, 22, 3, 6, 9, 12, 14, 17, 20, 23]   # bottom ladder (Q pins)
U6_SEQ = [2, 5, 8, 3, 6, 9]


def slot_x(s): return CORRIDOR_CENTRE + CORR_PITCH * (s - 10.5)


def slot_function():
    """corridor slot -> NOR address function ('A0'..'A21')."""
    f = {0: "A0", 21: "A16"}
    for s, p in enumerate(CORRIDOR_TOP, start=1):
        f[s] = NOR_ADDR_ROW[p]
    return f


def register_map():
    """Return {(reg, q_pin): ('addr', n) | ('ctl', name)} and {(reg, d_pin): ('data', nor_index, dq) | ('miso',)}."""
    sf = slot_function()
    q = {}
    for n, k in enumerate(U5_SEQ):
        q[(0, k)] = ("addr", int(sf[n][1:]))
    for n, k in enumerate(U6_SEQ):
        q[(1, k)] = ("addr", int(sf[21 - n][1:]))
    ctl_g1 = [11, 12]                                  # addr_oe_n group: LEDs
    ctl_g2 = [13, 14, 16, 17, 19, 20, 22, 23]          # ctl_oe_n group
    for k, name in zip(ctl_g1, ["led[0]", "led[1]"]):
        q[(1, k)] = ("ctl", name)
    for k, name in zip(ctl_g2, ["mosi", "cs_flash_n", "cs_sram_n", "cs_uart_n", "sync",
                                 "spare[0]", "spare[1]", "spare[2]"]):
        q[(1, k)] = ("ctl", name)
    d = {}
    for reg, pairs in ((0, RIBBON_A), (1, RIBBON_B)):
        for dq_i, d_i in pairs:
            d[(reg, 48 - d_i)] = ("data", reg, NOR_DQ[25 + dq_i])
    d[(1, 48 - MISO_D_I)] = ("miso",)
    return q, d


def ribbon_lines(reg):
    """Data lines of one ribbon, ordered from the 595 side outwards: list of (dq_i, d_i or None)."""
    pairs = RIBBON_A if reg == 0 else RIBBON_B + [(UNPAIRED_B, None)]
    pairs = sorted(pairs, key=lambda t: t[0])
    return pairs if reg == 0 else pairs[::-1]          # A: 595s on the left; B: on the right


def sr_map():
    """{(chip, Qn): (nor_index, dq)} for the four 595s. Line 0,1 of each ribbon take Q0 of
    the upper/lower chip (router finishes those); lines 2..8 -> upper Q1..Q7, 9..15 -> lower Q1..Q7."""
    m = {}
    for reg, chips in ((0, (0, 1)), (1, (2, 3))):
        lines = ribbon_lines(reg)
        for l, (dq_i, _) in enumerate(lines):
            dq = NOR_DQ[25 + dq_i]
            if l == 0: m[(chips[0], 0)] = (reg, dq)
            elif l == 1: m[(chips[1], 0)] = (reg, dq)
            elif l <= 8: m[(chips[0], l - 1)] = (reg, dq)
            else: m[(chips[1], l - 8)] = (reg, dq)
    return m


def data_net(reg, dq):
    return f"data[{16 * reg + dq}]"
