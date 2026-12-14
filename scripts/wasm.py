"""wee2 assembler: cycle-exact code -> state table (romc.Program).

Model
-----
A program is a list of instructions. Each instruction occupies exactly one
clock: it sets the outputs for that cycle and chooses the next instruction and
the new values of a few small variables ("vars") from the current vars and the
miso bit. The machine state is (instruction, vars): the assembler walks every
reachable pair from reset and numbers them, so vars cost table space only for
the values that actually occur. There are no registers, carry or opcode
fields in hardware; any bit of the state means whatever the code there says.

miso timing (as wired): the `miso` an instruction sees is the bit the selected
SPI device drove during the PREVIOUS cycle. A device answering a command whose
last bit went out in cycle k drives its first data bit in cycle k+1, which
the instruction in cycle k+2 sees. The helpers below handle this.

Frame timing: every instruction reached from the label "frame" gets a cycle
number t (0 at "frame"). Paths that rejoin must agree on t, and the jump
back to "frame" must happen at t = FRAME - 1. `sync` comes from t unless an
instruction sets it, so video timing cannot drift.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable

import romc

# --------------------------------------------------------------- NTSC timing

LINE = 455                 # clocks per line at 7.15909 MHz (= 2 x colour subcarrier)
LINES = 262                # progressive ("240p") frame
FRAME = LINE * LINES
HSYNC = 34                 # 4.75 us
VSYNC_LINES = (0, 1, 2)    # broad pulses: sync low except the last HSYNC clocks


def ntsc_sync(t: int) -> int:
    line, x = divmod(t % FRAME, LINE)
    if line in VSYNC_LINES:
        return 0 if x < LINE - HSYNC else 1
    return 0 if x < HSYNC else 1


# ---------------------------------------------------------------- the code

Vars = dict[str, int]
OutFn = Callable[[Vars], dict[str, int]]
StepFn = Callable[[Vars, int], Any]   # -> vars | (vars, label) | label | None


@dataclass
class Ins:
    out: dict[str, int] | OutFn = field(default_factory=dict)
    step: StepFn | None = None
    jump: str | None = None           # unconditional next label (else pc+1)
    note: str = ""


class Code:
    def __init__(self):
        self.ins: list[Ins] = []
        self.labels: dict[str, int] = {}

    # -- building
    def label(self, name: str) -> None:
        if name in self.labels:
            raise ValueError(f"label {name!r} defined twice")
        self.labels[name] = len(self.ins)

    def op(self, out=None, step=None, jump=None, note="") -> None:
        self.ins.append(Ins(out or {}, step, jump, note))

    def idle(self, n: int, **out) -> None:
        for _ in range(n):
            self.op(dict(out))

    # -- SPI (one bit per clock, MSB first)
    def spi_const(self, cs: str, value: int, nbits: int, **out) -> None:
        """Send a constant with chip select `cs` low."""
        for b in range(nbits - 1, -1, -1):
            self.op({cs: 0, "mosi": (value >> b) & 1, **out})

    def spi_var(self, cs: str, var: str, nbits: int, keep: bool = True, **out) -> None:
        """Send the low nbits of vars[var]; drop the var after unless keep."""
        for b in range(nbits - 1, -1, -1):
            last = b == 0 and not keep
            self.op(lambda v, b=b: {cs: 0, "mosi": (v[var] >> b) & 1, **out},
                    step=(lambda v, m: {k: x for k, x in v.items() if k != var}) if last else None)

    def spi_read(self, cs: str, var: str, nbits: int, mosi: int = 0, **out) -> None:
        """Clock in nbits into vars[var] (MSB first), starting right after a
        command: the first instruction waits out the 2-cycle latency."""
        self.op({cs: 0, "mosi": mosi, **out})                    # device drives bit 0
        self.op({cs: 0, "mosi": mosi, **out})                    # we see... next cycle
        for i in range(nbits):
            first = i == 0
            final = i == nbits - 1
            o = {cs: 0, "mosi": mosi, **out}
            if final:
                o = dict(out)                                    # cs back high
            self.op(o, step=lambda v, m, first=first: {**v, var: (0 if first else v[var]) << 1 | m})

    # -- assembly
    def assemble(self, start_label: str = "frame", frame: int | None = FRAME,
                 sync_fn: Callable[[int], int] | None = ntsc_sync,
                 max_states: int = 1 << romc.STATE_BITS) -> "Assembled":
        return Assembled(self, start_label, frame, sync_fn, max_states)


def _key(v: Vars) -> tuple:
    return tuple(sorted(v.items()))


class Assembled:
    """Reachable (pc, vars) states, numbered in BFS order from reset."""

    def __init__(self, code: Code, start_label, frame, sync_fn, max_states):
        self.code = code
        ins = code.ins
        if not ins:
            raise ValueError("empty program")
        start = code.labels.get(start_label)
        t_of_pc: dict[int, int] = {}
        if start is not None:
            t_of_pc[start] = 0
        index: dict[tuple, int] = {}
        order: list[tuple] = []
        succ: list[tuple[int, int]] = []
        outs: list[dict[str, int]] = []

        def get(pc: int, v: Vars) -> int:
            k = (pc, _key(v))
            if k not in index:
                if len(order) >= max_states:
                    raise OverflowError(f"more than {max_states} states")
                index[k] = len(order)
                order.append(k)
            return index[k]

        get(0, {})
        i = 0
        while i < len(order):
            pc, vk = order[i]
            v = dict(vk)
            I = ins[pc]
            t = t_of_pc.get(pc)
            o = I.out(v) if callable(I.out) else dict(I.out)
            if sync_fn is not None and t is not None and "sync" not in o:
                o["sync"] = sync_fn(t)
            outs.append(o)
            nxt = []
            for m in (0, 1):
                r = I.step(dict(v), m) if I.step else None
                nv, lab = v, I.jump
                if isinstance(r, tuple):
                    nv, lab = r
                elif isinstance(r, str):
                    lab = r
                elif isinstance(r, dict):
                    nv = r
                npc = code.labels[lab] if lab is not None else pc + 1
                if npc >= len(ins):
                    raise IndexError(f"pc {pc} ({I.note}) runs off the end")
                if t is not None and frame is not None:
                    nt = t + 1
                    if npc == start:
                        if nt != frame:
                            raise ValueError(f"frame loop at t={nt}, want {frame} (pc {pc} {I.note})")
                        nt = 0
                    if t_of_pc.setdefault(npc, nt) != nt:
                        raise ValueError(f"pc {npc} reached at t={nt} and t={t_of_pc[npc]}")
                elif t is None and npc == start:
                    pass
                nxt.append(get(npc, nv))
            succ.append(tuple(nxt))
            i += 1
        self.order, self.succ, self.outs, self.t_of_pc = order, succ, outs, t_of_pc

    def __len__(self) -> int:
        return len(self.order)

    def program(self) -> romc.Program:
        p = romc.Program()
        for i, (pc, vk) in enumerate(self.order):
            n0, n1 = self.succ[i]
            p.state(f"s{i}", self.outs[i], (f"s{n0}", f"s{n1}"))
        return p

    def write(self, prefix) -> None:
        self.program().write(prefix)
        with open(f"{prefix}.lst", "w") as f:
            for i, (pc, vk) in enumerate(self.order):
                t = self.t_of_pc.get(pc)
                f.write(f"{i:06x} pc={pc} t={t} {dict(vk) or ''} {self.code.ins[pc].note}\n")
