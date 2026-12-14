"""wee2 ROM compiler: a state table -> NOR flash images for U3 and U4.

The machine (read from the board netlist, sim/verilog/wee2_top.sv):

  * Every clock the registers U5/U6 latch the 32-bit word the NOR pair outputs.
  * 21 of those bits feed back as the next state. One more address bit is the
    latched `miso`. So the table address is (state, miso), and every state
    branches two ways on the last SPI bit read.
  * 10 bits are outputs: mosi, cs_flash_n, cs_sram_n, cs_uart_n, sync,
    led0, led1, spare0..2. SCK is the inverted register clock, so one state is
    exactly one SPI bit.

Programs are Moore machines. A state has outputs (held while in it) and a
successor for miso=0 and miso=1. The word stored at (S, m) is therefore
"code of S.next[m], with the outputs of that successor".

Reset: the address pulls select address 0 with miso pulled low, and the
registers repeatedly latch ROM[0] until reset releases. State code 0 is
the reset state; it must have the idle outputs and must not branch on miso.

Usage as a library (what an assembler targets):

    from romc import Program
    p = Program()
    p.state("reset", next="top")
    p.state("top", out={"led0": 1}, next="top")
    p.write("build/rom")          # rom_lo/rom_hi .hex (sim) and .bin (flash)

or from a state file:

    python3 scripts/romc.py prog.states -o build/rom

State file: one state per line, `#` comments.

    name: [signal=0|1 ...] -> next              # same successor either way
    name: [signal=0|1 ...] -> next0 | next1     # branch on miso (0 | 1)

Unlisted outputs take their idle value (all chip selects high, sync high,
mosi/LEDs/spare low). The first state is the reset state.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NETLIST = ROOT / "sim" / "verilog" / "wee2_top.sv"

STATE_BITS = 21
IDLE = {
    "mosi": 0, "cs_flash_n": 1, "cs_sram_n": 1, "cs_uart_n": 1, "sync": 1,
    "led0": 0, "led1": 0, "spare0": 0, "spare1": 0, "spare2": 0,
}
NET_TO_OUT = {
    "mosi": "mosi", "cs_flash_n": "cs_flash_n", "cs_sram_n": "cs_sram_n",
    "cs_uart_n": "cs_uart_n", "sync": "sync", "led[0]": "led0", "led[1]": "led1",
    "spare[0]": "spare0", "spare[1]": "spare1", "spare[2]": "spare2",
}


# ---------------------------------------------------------------- the board

class Board:
    """Bit mapping between logical (state, miso, outputs) and chip pins."""

    def __init__(self, netlist: Path = NETLIST):
        text = netlist.read_text()
        inst = {
            ref: dict(re.findall(r"\.(\w+)\s*\(([^)]*)\)", body))
            for ref, body in re.findall(r"\w+ (U\d+) \((.*?)\n  \);", text, re.S)
        }
        # Registers: D net -> Q net, per bit.
        d_to_q: dict[str, str] = {}
        for ref in ("U5", "U6"):
            pins = inst[ref]
            for half in (1, 2):
                for k in range(1, 9):
                    d_to_q[pins[f"P{half}D{k}"]] = pins[f"P{half}Q{k}"]

        def idx(net: str, vec: str) -> int | None:
            m = re.fullmatch(rf"{vec}\[(\d+)\]", net)
            return int(m[1]) if m else None

        # State bits: data[d] -> addr[a]. Ordered by data index for stable codes.
        self.state_bits: list[tuple[int, int]] = sorted(
            (idx(d, "data"), idx(q, "addr"))
            for d, q in d_to_q.items()
            if idx(d, "data") is not None and idx(q, "addr") is not None
        )
        miso_q = d_to_q.get("miso")
        self.miso_addr = idx(miso_q, "addr") if miso_q else None
        self.out_bits: dict[str, int] = {
            NET_TO_OUT[q]: idx(d, "data")
            for d, q in d_to_q.items()
            if q in NET_TO_OUT and idx(d, "data") is not None
        }
        if len(self.state_bits) != STATE_BITS or self.miso_addr is None:
            sys.exit(f"netlist: expected {STATE_BITS} state bits and a miso bit, "
                     f"got {len(self.state_bits)} and {self.miso_addr}")
        if set(self.out_bits) != set(IDLE):
            sys.exit(f"netlist: outputs {sorted(self.out_bits)} != {sorted(IDLE)}")

        # Flash pins: chip address bit k <- addr[a]; chip DQk -> data[d].
        self.chips = {}
        for ref, name in (("U3", "lo"), ("U4", "hi")):
            pins = inst[ref]
            a = [idx(pins[f"A{k}"], "addr") for k in range(22)]
            d = [idx(pins[f"DQ{k}"], "data") for k in range(16)]
            if None in a or None in d:
                sys.exit(f"netlist: {ref} has a non-bus address or data pin")
            self.chips[name] = (a, d)

    def bus_addr(self, state: int, miso: int) -> int:
        bus = miso << self.miso_addr
        for b, (_, a) in enumerate(self.state_bits):
            bus |= ((state >> b) & 1) << a
        return bus

    def bus_word(self, state: int, outs: dict[str, int]) -> int:
        word = 0
        for b, (d, _) in enumerate(self.state_bits):
            word |= ((state >> b) & 1) << d
        for name, d in self.out_bits.items():
            word |= (outs[name] & 1) << d
        return word

    def chip_view(self, name: str, bus_addr: int, bus_word: int) -> tuple[int, int]:
        a, d = self.chips[name]
        addr = sum(((bus_addr >> a[k]) & 1) << k for k in range(22))
        data = sum(((bus_word >> d[k]) & 1) << k for k in range(16))
        return addr, data


# -------------------------------------------------------------- the program

class Program:
    def __init__(self):
        self.order: list[str] = []
        self.outs: dict[str, dict[str, int]] = {}
        self.next: dict[str, tuple[str, str]] = {}

    def state(self, name: str, out: dict[str, int] | None = None,
              next: str | tuple[str, str] | None = None) -> str:
        if name in self.outs:
            raise ValueError(f"state {name!r} defined twice")
        out = dict(out or {})
        bad = set(out) - set(IDLE)
        if bad:
            raise ValueError(f"{name}: unknown outputs {sorted(bad)}")
        if next is None:
            raise ValueError(f"{name}: no successor")
        n0, n1 = (next, next) if isinstance(next, str) else next
        self.order.append(name)
        self.outs[name] = {**IDLE, **out}
        self.next[name] = (n0, n1)
        return name

    def check(self) -> None:
        if not self.order:
            raise ValueError("empty program")
        if len(self.order) > 1 << STATE_BITS:
            raise ValueError(f"{len(self.order)} states > {1 << STATE_BITS}")
        missing = {n for pair in self.next.values() for n in pair} - set(self.outs)
        if missing:
            raise ValueError(f"undefined states: {sorted(missing)[:10]}")
        r = self.order[0]
        if self.outs[r] != IDLE:
            raise ValueError(f"reset state {r!r} must have idle outputs")
        if self.next[r][0] != self.next[r][1]:
            raise ValueError(f"reset state {r!r} must not branch on miso")

    def codes(self) -> dict[str, int]:
        return {n: i for i, n in enumerate(self.order)}

    def images(self, board: Board) -> dict[str, dict[int, int]]:
        self.check()
        code = self.codes()
        img: dict[str, dict[int, int]] = {"lo": {}, "hi": {}}
        for name in self.order:
            for m in (0, 1):
                t = self.next[name][m]
                ba = board.bus_addr(code[name], m)
                bw = board.bus_word(code[t], self.outs[t])
                for chip in img:
                    a, d = board.chip_view(chip, ba, bw)
                    img[chip][a] = d
        return img

    def write(self, prefix: str | Path, board: Board | None = None) -> dict[str, int]:
        board = board or Board()
        img = self.images(board)
        prefix = Path(prefix)
        prefix.parent.mkdir(parents=True, exist_ok=True)
        for chip, words in img.items():
            # Sparse hex for $readmemh; unwritten words stay erased (FFFF).
            with open(f"{prefix}_{chip}.hex", "w") as f:
                last = None
                for a in sorted(words):
                    if a != (last or -2) + 1:
                        f.write(f"@{a:06x}\n")
                    f.write(f"{words[a]:04x}\n")
                    last = a
            # Full image for a programmer: 4M words, little-endian, erased FFFF.
            buf = bytearray(b"\xff" * (2 << 22))
            for a, w in words.items():
                buf[2 * a] = w & 0xFF
                buf[2 * a + 1] = w >> 8
            Path(f"{prefix}_{chip}.bin").write_bytes(buf)
        with open(f"{prefix}.map", "w") as f:
            for name, c in self.codes().items():
                f.write(f"{c:06x} {name}\n")
        return self.codes()


# ------------------------------------------------------------ state files

LINE = re.compile(r"^\s*([\w.$\[\]]+)\s*:\s*(.*?)\s*->\s*([\w.$\[\]]+)\s*(?:\|\s*([\w.$\[\]]+))?\s*$")


def parse(text: str) -> Program:
    p = Program()
    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        m = LINE.match(line)
        if not m:
            raise SyntaxError(f"line {n}: {raw!r}")
        name, outs, n0, n1 = m.groups()
        out = {}
        for tok in outs.split():
            sig, _, val = tok.partition("=")
            if val not in ("0", "1"):
                raise SyntaxError(f"line {n}: {tok!r} (want signal=0|1)")
            out[sig] = int(val)
        p.state(name, out, (n0, n1 or n0))
    return p


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("states", type=Path)
    ap.add_argument("-o", "--out", default="build/rom")
    args = ap.parse_args()
    prog = parse(args.states.read_text())
    codes = prog.write(args.out)
    print(f"{len(codes)} states -> {args.out}_lo/_hi .hex/.bin, {args.out}.map")
    return 0


if __name__ == "__main__":
    sys.exit(main())
