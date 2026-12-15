"""Read the board's SystemVerilog, sim/verilog/wee2_top.sv: the source of truth
for what is on the board and how it connects. Shared by the converters (KiCad,
atopile) and the checks.

The file is structural, in a fixed subset this reader checks:

  wire name;  wire [h:l] name;                     nets
  assign gnd = 1'b0;  assign vcc = 1'b1;           the rails
  assign (weak0, weak1) net = 1'b0;  // R62       a pull resistor's effect
  (* mpn="..", lcsc="..", package="..", value="..", ... *)
  MODULE REF ( (* pad="1" *) .PIN (net), ... );    a part, one port per pad

Anything else is an error, so nothing in the file is silently ignored.
Verilator passes no weak drive through a module port, so a resistor's model
can't pull its net: each resistor between a signal and a rail has its weak
assign in the top, and check() pairs the two.

    python3 scripts/svboard.py          summary and the checks
"""
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOP = ROOT / "sim" / "verilog" / "wee2_top.sv"
RAILS = {"gnd": "1'b0", "vcc": "1'b1"}

ATTRS = re.compile(r"\(\*(.*?)\*\)", re.S)
ATTR = re.compile(r'\s*(\w+)\s*=\s*"([^"]*)"\s*(?:,|$)')
WIRE = re.compile(r"wire\s*(?:\[(\d+):(\d+)\])?\s*(\w+)")
RAIL = re.compile(r"assign\s+(\w+)\s*=\s*(1'b[01])")
PULL = re.compile(r"assign\s*\(\s*weak0\s*,\s*weak1\s*\)\s*([\w\[\]]+)\s*=\s*(1'b[01])")
INST = re.compile(r"(\w+)\s+(\w+)\s*\((.*)\)", re.S)
CONN = re.compile(r"\.(\w+)\s*\(\s*([\w\[\]]*)\s*\)")


@dataclass
class Part:
    ref: str
    module: str
    attrs: dict
    pins: list = field(default_factory=list)   # (pin, pad, net or None)

    def pads(self):
        return {pad: net for _pin, pad, net in self.pins}


@dataclass
class Board:
    parts: dict          # ref -> Part
    nets: set            # every bit: "addr[3]", "n_19"
    rails: dict          # net -> value
    pulls: dict          # net -> (value, [refs named in the comment])


def attrs(text, where):
    out, pos = {}, 0
    text = text.strip()
    while pos < len(text):
        m = ATTR.match(text, pos)
        if not m:
            sys.exit(f"{where}: can't read the attributes at: {text[pos:pos + 40]!r}")
        out[m[1]] = m[2]
        pos = m.end()
    return out


def split_top(text):
    """Split at commas outside (* *) and ( )."""
    parts, depth, cur, i = [], 0, "", 0
    while i < len(text):
        c = text[i]
        if text.startswith("(*", i):
            j = text.index("*)", i) + 2
            cur += text[i:j]
            i = j
            continue
        if c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
        if c == "," and depth == 0:
            parts.append(cur)
            cur = ""
        else:
            cur += c
        i += 1
    if cur.strip():
        parts.append(cur)
    return parts


def read(path: Path = TOP) -> Board:
    src = path.read_text()
    # each pull's comment names its resistors: keep them before comments go
    pull_refs = {m[1]: re.findall(r"\b(R\d+)\b", m[2])
                 for m in re.finditer(r"assign\s*\(\s*weak0[^;]*?([\w\[\]]+)\s*=\s*1'b[01]\s*;([^\n]*)", src)}
    text = re.sub(r"//[^\n]*", "", src)
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    text = re.sub(r"`\w+[^\n]*", "", text)
    m = re.search(r"module\s+wee2_top\s*;(.*)endmodule", text, re.S)
    if not m:
        sys.exit(f"{path}: no module wee2_top")
    b = Board({}, set(), {}, {})
    declared = {}
    for st in m[1].split(";"):
        st = st.strip()
        if not st:
            continue
        where = f"{path.name}: {st[:60]!r}"
        if w := WIRE.fullmatch(st):
            name = w[3]
            if w[1] is not None:
                hi, lo = int(w[1]), int(w[2])
                for i in range(min(hi, lo), max(hi, lo) + 1):
                    b.nets.add(f"{name}[{i}]")
                declared[name] = "vector"
            else:
                b.nets.add(name)
                declared[name] = "scalar"
        elif r := RAIL.fullmatch(st):
            b.rails[r[1]] = r[2]
        elif p := PULL.fullmatch(st):
            b.pulls[p[1]] = (p[2], pull_refs.get(p[1], []))
        else:
            a = {}
            body = st
            if body.startswith("(*"):
                am = ATTRS.match(body)
                a = attrs(am[1], where)
                body = body[am.end():].strip()
            im = INST.fullmatch(body)
            if not im:
                sys.exit(f"{where}: not a wire, an assign or a part")
            part = Part(im[2], im[1], a)
            for c in split_top(im[3]):
                c = c.strip()
                ca = {}
                if c.startswith("(*"):
                    am = ATTRS.match(c)
                    ca = attrs(am[1], f"{im[2]}")
                    c = c[am.end():].strip()
                cm = CONN.fullmatch(c)
                if not cm:
                    sys.exit(f"{im[2]}: can't read the connection {c!r}")
                if "pad" not in ca:
                    sys.exit(f"{im[2]}.{cm[1]}: no (* pad=\"..\" *)")
                part.pins.append((cm[1], ca["pad"], cm[2] or None))
            if part.ref in b.parts:
                sys.exit(f"{part.ref}: two parts with this designator")
            b.parts[part.ref] = part
    return b


def check(b: Board) -> list[str]:
    """What's wrong with the board as written: each a line."""
    errs = []
    for ref, p in b.parts.items():
        pads = [pad for _, pad, _ in p.pins]
        if len(pads) != len(set(pads)):
            errs.append(f"{ref}: a pad numbered twice")
        for pin, pad, net in p.pins:
            if net and net not in b.nets:
                errs.append(f"{ref}.{pin} (pad {pad}): net {net} has no wire")
    # pulls: each resistor between a signal and a rail, and each weak assign
    want = {}
    for ref, p in b.parts.items():
        if p.module != "R":
            continue
        nets = [n for _, _, n in p.pins]
        for x, y in ((nets[0], nets[1]), (nets[1], nets[0])):
            if y in RAILS and x and x not in RAILS:
                want.setdefault(x, []).append((ref, RAILS[y]))
    for net, rs in want.items():
        got = b.pulls.get(net)
        if not got:
            errs.append(f"{net}: pulled by {', '.join(r for r, _ in rs)} but no weak assign")
            continue
        for r, v in rs:
            if v != got[0]:
                errs.append(f"{net}: {r} pulls to {v}, the weak assign gives {got[0]}")
            if r not in got[1]:
                errs.append(f"{net}: the weak assign's comment doesn't name {r}")
    for net, (v, refs) in b.pulls.items():
        if net not in want:
            errs.append(f"{net}: a weak assign with no resistor to a rail")
        for r in refs:
            if r not in [x for x, _ in want.get(net, [])]:
                errs.append(f"{net}: the weak assign names {r}, which doesn't pull it")
    for rail, v in RAILS.items():
        if rail in b.nets and b.rails.get(rail) != v:
            errs.append(f"{rail}: not assigned {v}")
    return errs


if __name__ == "__main__":
    b = read()
    n = sum(len(p.pins) for p in b.parts.values())
    print(f"{len(b.parts)} parts, {len(b.nets)} nets, {n} pads, {len(b.pulls)} pulls")
    errs = check(b)
    for e in errs:
        print(" ", e)
    sys.exit(1 if errs else 0)
