"""The terminal's assembler: cycle-exact code -> state table (romc.Program).

As scripts/wasm.py (an instruction is one clock; it sets the outputs and,
from the vars and the miso bit, picks the next instruction and vars; the
machine state is (instruction, vars), numbered by walking every reachable
pair), with two additions:

- Loops. A region whose body is a whole number of lines may repeat: its
  instructions are visited at several frame times, all the same distance
  into a line, so the sync they output is the same each time. The loop's
  exit label is given its frame time explicitly (the iteration count is
  data, kept outside the state). A region must not reach the vsync lines.
- Bit plans (Plan): a stretch of code laid out clock by clock: chip
  selects, mosi (a constant, a function of the vars, or a relay of miso),
  miso captures into vars, and a check that no device drives miso while
  sync is low (luma is miso itself: a 1 there spoils the sync tip).

miso timing (as wired): the miso an instruction sees is the bit driven in
the previous clock; a relayed bit reaches mosi two clocks after it was
driven.
"""
from __future__ import annotations

import pathlib
import sys
from dataclasses import dataclass, field
from typing import Any, Callable

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / "scripts"))
import romc  # noqa: E402

LINE, LINES = 456, 262          # 456 clocks a line: 57 bytes (see term.py)
FRAME = LINE * LINES
HSYNC = 34
VSYNC_LINES = (0, 1, 2)


def sync_at(t: int) -> int:
    line, x = divmod(t % FRAME, LINE)
    if line in VSYNC_LINES:
        return 0 if x < LINE - HSYNC else 1
    return 0 if x < HSYNC else 1


Vars = dict[str, int]


@dataclass
class Ins:
    out: Any = field(default_factory=dict)        # dict or fn(vars) -> dict
    step: Callable | None = None                   # fn(vars, m) -> vars | (vars, label) | label | None
    jump: str | None = None
    note: str = ""
    drives: Any = False                            # a device drives miso this clock (bool or fn(vars))


class Code:
    def __init__(self):
        self.ins: list[Ins] = []
        self.labels: dict[str, int] = {}
        self.label_t: dict[str, int] = {}          # labels with a given frame time
        self.loops: list[tuple[int, int, int]] = []  # (first pc, end pc, period)

    def label(self, name: str, t: int | None = None) -> None:
        if name in self.labels:
            raise ValueError(f"label {name!r} defined twice")
        self.labels[name] = len(self.ins)
        if t is not None:
            self.label_t[name] = t

    def op(self, out=None, step=None, jump=None, note="", drives=False) -> None:
        self.ins.append(Ins(out if out is not None else {}, step, jump, note, drives))

    def idle(self, n: int, keep: tuple = (), note: str = "", **out) -> None:
        for _ in range(n):
            self.op(dict(out), step=_keep(keep), note=note)

    def loop(self, first_label: str, end_label: str, period: int) -> None:
        if period % LINE:
            raise ValueError("a loop's period must be whole lines")
        self.loops.append((self.labels[first_label], self.labels[end_label], period))

    def assemble(self, start_label="frame", max_states=1 << romc.STATE_BITS) -> "Assembled":
        return Assembled(self, start_label, max_states)


def _keep(names):
    names = tuple(names)
    return lambda v, m: {k: v[k] for k in names if k in v}


def _key(v: Vars) -> tuple:
    return tuple(sorted(v.items()))


class Assembled:
    def __init__(self, code: Code, start_label, max_states):
        self.code = code
        ins = code.ins
        start = code.labels[start_label]
        forced = {code.labels[n]: t for n, t in code.label_t.items()}
        in_loop = {}
        for a, b, p in code.loops:
            for pc in range(a, b):
                in_loop[pc] = p
        t_of_pc: dict[int, int] = {start: 0}
        index: dict[tuple, int] = {}
        order, succ, outs = [], [], []
        hits = []

        def get(pc, v):
            k = (pc, _key(v))
            if k not in index:
                if len(order) >= max_states:
                    raise OverflowError(f"more than {max_states} states")
                index[k] = len(order)
                order.append(k)
            return index[k]

        def at(npc, nt):
            if npc in forced:
                nt = forced[npc]
            old = t_of_pc.get(npc)
            if old is None:
                t_of_pc[npc] = nt
            elif old != nt:
                p = in_loop.get(npc)
                if not (p and (nt - old) % p == 0):
                    raise ValueError(f"pc {npc} ({ins[npc].note}) at t={nt} and t={old}")

        get(0, {})
        i = 0
        while i < len(order):
            pc, vk = order[i]
            v = dict(vk)
            I = ins[pc]
            t = t_of_pc.get(pc)
            o = I.out(v) if callable(I.out) else dict(I.out)
            if t is not None and "sync" not in o:
                o["sync"] = sync_at(t)
            d = I.drives(v) if callable(I.drives) else I.drives
            if d and t is not None and not o["sync"]:
                hits.append((pc, t, I.note))
            outs.append(o)
            nxt = []
            for m in (0, 1):
                r = I.step(dict(v), m) if I.step else {}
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
                if t is not None:
                    nt = t + 1
                    if npc == start:
                        if nt != FRAME:
                            raise ValueError(f"frame loop at t={nt}, want {FRAME} ({I.note})")
                        nt = 0
                    at(npc, nt)
                nxt.append(get(npc, nv))
            succ.append(tuple(nxt))
            i += 1
        if hits:
            pc, t, note = hits[0]
            raise ValueError(f"{len(hits)} states drive miso during sync, e.g. pc {pc} t={t} "
                             f"(line {t // LINE} x {t % LINE}) {note}")
        self.order, self.succ, self.outs, self.t_of_pc = order, succ, outs, t_of_pc

    def __len__(self):
        return len(self.order)

    def program(self) -> romc.Program:
        p = romc.Program()
        for i, (pc, vk) in enumerate(self.order):
            n0, n1 = self.succ[i]
            p.state(f"s{i}", self.outs[i], (f"s{n0}", f"s{n1}"))
        return p

    def write(self, prefix) -> None:
        self.program().write(prefix)


# ------------------------------------------------------------ bit plans

class Plan:
    """A stretch of code laid out clock by clock, then emitted. x is a
    position in the plan (the caller keeps it aligned with the frame: a
    plan emitted at a line's start has x = clocks into that line, etc.).

    sel(x0, x1, cs, when=None): chip select low for x0 <= x < x1 (when(vars)
        -> bool makes it conditional).
    put(x, bit): mosi at x: 0/1, or fn(vars) -> bit.
    send(x0, cs, value, nbits): value (int or fn(vars)) on mosi, MSB first.
    drive(x0, x1): a device may drive a 1 on miso there (the assembler
        checks it against sync).
    capture(x, var): the bit driven at x is shifted into vars[var].
    relay(x): the bit driven at x goes out on mosi at x + 2.
    set(x, fn): at instruction x, vars = fn(vars, m), after the captures.
    branch(x, fn): instruction x picks a label: fn(vars, m) -> label | None.
    drop(x, *names): vars that die at x (before its captures).
    """

    def __init__(self):
        self.c: dict[int, dict] = {}
        self.n = 0

    def _at(self, x):
        self.n = max(self.n, x + 1)
        return self.c.setdefault(x, {"cs": {}, "mosi": None, "caps": [], "drv": False,
                                     "branch": None, "sets": [], "drops": [], "adds": []})

    def sel(self, x0, x1, cs, when=None):
        for x in range(x0, x1):
            d = self._at(x)["cs"]
            if cs in d and d[cs] is not when:
                raise ValueError(f"{cs} selected twice at {x}")
            d[cs] = when

    def put(self, x, bit):
        s = self._at(x)
        if s["mosi"] is not None and not (s["mosi"] is bit or (not callable(bit) and s["mosi"] == bit)):
            raise ValueError(f"mosi conflict at {x}")
        s["mosi"] = bit

    def send(self, x0, cs, value, nbits, when=None):
        for i in range(nbits):
            if cs:
                self.sel(x0 + i, x0 + i + 1, cs, when)
            if callable(value):
                self.put(x0 + i, lambda v, i=i: (value(v) >> (nbits - 1 - i)) & 1)
            else:
                self.put(x0 + i, (value >> (nbits - 1 - i)) & 1)

    def drive(self, x0, x1):
        for x in range(x0, x1):
            self._at(x)["drv"] = True

    def capture(self, x, var):
        self._at(x + 1)["caps"].append(var)

    def relay(self, x):
        self._at(x + 1)["caps"].append("d")
        self.put(x + 2, "d")

    def branch(self, x, fn):
        self._at(x)["branch"] = fn

    def set(self, x, fn):
        self._at(x)["sets"].append(fn)

    def drop(self, x, *names):
        self._at(x)["drops"].extend(names)

    def alive(self, x, *names):
        """Vars that a set() at x introduces, alive from x on."""
        self._at(x)["adds"].extend(names)

    def emit(self, code: Code, note: str, x0: int, x1: int, live=(), end_jump=None):
        """Emit instructions x0 <= x < x1; live: the vars alive at x0."""
        live = set(live)
        for x in range(x0, x1):
            s = self._at(x)
            for nm in s["drops"]:
                live.discard(nm)
            mo, cs = s["mosi"], dict(s["cs"])
            caps, sets, br = list(s["caps"]), list(s["sets"]), s["branch"]
            for cv in caps:
                if cv != "d":
                    live.add(cv)
            live.update(s["adds"])
            lv = frozenset(live)
            dynamic = callable(mo) or mo == "d" or any(w is not None for w in cs.values())

            def out(v, mo=mo, cs=cs):
                o = {c: 0 for c, w in cs.items() if w is None or w(v)}
                if mo == "d":
                    o["mosi"] = v["d"]
                elif callable(mo):
                    o["mosi"] = mo(v)
                elif mo is not None:
                    o["mosi"] = mo
                return o

            def step(v, m, caps=caps, sets=sets, br=br, lv=lv):
                nv = {k: v[k] for k in lv if k in v}
                for cv in caps:
                    nv[cv] = m if cv == "d" else (nv.get(cv, 0) << 1 | m)
                for fn in sets:
                    nv = fn(nv, m)
                if br is not None:
                    lab = br({**v, **nv}, m)     # it still sees vars dropped here
                    if lab is not None:
                        return nv, lab
                return nv

            jump = end_jump if (x == x1 - 1 and end_jump) else None
            code.op(out if dynamic else out({}), step=step, jump=jump,
                    note=f"{note} {x}", drives=s["drv"])
