"""Bring a board atopile laid out into the SystemVerilog source, or check one
against it. The source of truth is sim/verilog/wee2_top.sv, edited by hand
(scripts/svboard.py describes it); atopile is optional.

Reads atopile's layout (layouts/default, through tools/review/board.py:
designator, address in the .ato, pad -> net), its BOM (part numbers, LCSC,
package, value) and each part's .ato (pad -> pin name; for a part whose .ato
is not here, as when atopile's package cache .ato/ is absent, the names the
current wee2_top.sv gives it).

    python3 scripts/gen_verilog.py --check
        does atopile's layout match wee2_top.sv, pad for pad? (make review)
    python3 scripts/gen_verilog.py --import
        rewrite wee2_top.sv from atopile's layout, losing any edits to it;
        writes a port-only stub in sim/verilog/parts/ for a new part type
"""

import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools" / "review"))
from board import Board  # noqa: E402
import svboard  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "sim" / "verilog"
BOM = ROOT / "manufacturing" / "default" / "default.jlcpcb" / "default.bom.csv"
# Two-pad passives: generic modules (parts/passives.sv), p1 pad 1, p2 pad 2;
# HOLE, a mounting hole, has p1 only.
PASSIVE = {"R", "C", "L", "F", "D"}
RAILS = {"gnd", "vcc"}
ATTR_KEYS = (("address", None), ("mpn", "Partnumber"), ("manufacturer", "Manufacturer"),
             ("lcsc", "LCSC Part #"), ("package", "Footprint"), ("value", "Comment"))
HEADER = """\
// wee2's board: what is on it and how it connects. This file is the source of
// truth: edit it. Each part is an instance with its ordering data as
// attributes (mpn, manufacturer, lcsc, package, value; address: where it sat
// in rev A's .ato), and each of its pads a port connection marked with
// (* pad="N" *). The chips' behaviour is in parts/; R, C, L, F and D are
// passive, and HOLE a mounting hole (parts/passives.sv); they do nothing in the simulation, so each pull
// resistor also has a weak assign below, its comment naming the resistor
// (scripts/svboard.py checks the pairs). Brought in from atopile's layout of
// rev A by scripts/gen_verilog.py --import.
`timescale 1ns/1ps
`default_nettype none
"""

def ident(name: str) -> str:
    s = re.sub(r"[^A-Za-z0-9_]", "_", name)
    return ("n_" + s) if s[0].isdigit() else s


def bom_rows() -> dict[str, dict]:
    """designator -> the BOM's row (Footprint, Manufacturer, Partnumber, ...)."""
    out = {}
    with BOM.open(encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            for d in row["Designator"].split(","):
                out[d.strip()] = row
    return out


def find_part_ato(mpn: str) -> Path | None:
    for base in (ROOT / "parts", ROOT / ".ato"):
        for p in base.rglob("*.ato"):
            try:
                text = p.read_text(errors="ignore")
            except OSError:
                continue
            if f'.partnumber   &= "{mpn}"' in text or f'.partnumber &= "{mpn}"' in text:
                return p
    return None


LEAD = re.compile(
    r"\.'?([A-Za-z0-9_]+)'?:\s*ELEC::Interfaces::Electrical\s*\{.*?"
    r'regex\s*&=\s*"\\A\(\?:([^)]*)\)\\Z".*?\.\s*~\s*([A-Za-z0-9_]+)\s*\}',
    re.S,
)


def pad_names(ato: Path) -> dict[str, str]:
    """pad number -> pin name, from the part's is_lead declarations."""
    out = {}
    for _lead, pads, pin in LEAD.findall(ato.read_text()):
        for pad in pads.split("|"):
            out[pad] = pin
    return out


def read_board() -> list[dict]:
    b = Board()
    rows = []
    for ref, fp in b.footprints.items():
        pads = {}
        for p in fp.get("pads", []):
            num = str(p.get("pad_number") or "")
            pads[num] = b.pad_net.get(f"{ref}.{num}")
        rows.append({"ref": ref, "addr": b.address.get(ref), "pads": pads})
    return rows


INSTANCE = re.compile(r"^  (\w+) \w+ \($")
PORT = re.compile(r'^    (?:\(\* pad="(\S+)" \*\) )?\.(\w+)\s*\(.*\)[,]?(?:  // pad (\S+))?$')


def committed_pad_names() -> dict[str, dict[str, str]]:
    """module -> pad -> pin name, from the wee2_top.sv in the tree."""
    out, mod = defaultdict(dict), None
    f = OUT / "wee2_top.sv"
    for line in (f.read_text().splitlines() if f.exists() else []):
        m = INSTANCE.match(line)
        if m:
            mod = m[1]
            continue
        m = PORT.match(line)
        if m and mod and (m[1] or m[3]):
            out[mod][m[1] or m[3]] = m[2]
    return out


def kind(ref: str, pads: dict, row: dict) -> str:
    pre = re.sub(r"\d", "", ref)
    if pre == "H" and not row and set(pads) == {"1"}:
        return "HOLE"  # a mounting hole: no BOM line
    return pre if pre in PASSIVE and set(pads) == {"1", "2"} else ""


def ref_key(ref):
    return re.sub(r"\d", "", ref), int(re.sub(r"\D", "", ref) or 0)


def bit(net):
    """A layout net name as the SystemVerilog writes it."""
    if net is None:
        return None
    m = re.fullmatch(r"(.+)\[(\d+)\]", net)
    return f"{ident(m[1])}[{m[2]}]" if m else ident(net)


def check() -> int:
    layout = {r["ref"]: r for r in read_board() if r["ref"]}
    bom = bom_rows()
    sv = svboard.read()
    errs = []
    for ref in sorted(set(layout) - set(sv.parts), key=ref_key):
        errs.append(f"{ref}: on the layout, not in wee2_top.sv")
    for ref in sorted(set(sv.parts) - set(layout), key=ref_key):
        errs.append(f"{ref}: in wee2_top.sv, not on the layout")
    for ref in sorted(set(layout) & set(sv.parts), key=ref_key):
        want = {pad: bit(n) for pad, n in layout[ref]["pads"].items() if pad}
        got = sv.parts[ref].pads()
        for pad in sorted(set(want) | set(got), key=lambda x: (len(x), x)):
            if want.get(pad, "-") != got.get(pad, "-"):
                errs.append(f"{ref} pad {pad}: layout {want.get(pad, 'no pad')}, "
                            f"wee2_top.sv {got.get(pad, 'no pad')}")
        mpn = bom.get(ref, {}).get("Partnumber")
        if mpn and sv.parts[ref].attrs.get("mpn") != mpn:
            errs.append(f"{ref}: layout's BOM {mpn}, wee2_top.sv {sv.parts[ref].attrs.get('mpn')}")
    top = OUT.joinpath("wee2_top.sv").relative_to(ROOT)
    if not errs:
        print(f"{top} matches atopile's layout")
        return 0
    print(f"{top} differs from atopile's layout in {len(errs)} places:")
    for e in errs[:20]:
        print(" ", e)
    return 1


def write() -> None:
    bom = bom_rows()
    board = [r for r in read_board() if r["ref"]]
    known = committed_pad_names()

    # Pull-ups / pull-downs: two-pad resistors with one pad on a rail.
    pulls = defaultdict(list)
    for r in board:
        if r["ref"].startswith("R") and len(r["pads"]) == 2:
            a, b = r["pads"].values()
            for x, y in ((a, b), (b, a)):
                if y in RAILS and x and x not in RAILS:
                    pulls[x].append(("up" if y == "vcc" else "down", r["ref"]))

    nets: set[str] = set()
    instances, stubs = [], {}
    for r in sorted(board, key=lambda r: ref_key(r["ref"])):
        row = bom.get(r["ref"], {})
        mpn = row.get("Partnumber") or r["ref"]
        k = kind(r["ref"], r["pads"], row)
        if k:
            mod, names, ato = k, {"1": "p1", "2": "p2"}, None
        else:
            mod = ident(mpn)
            ato = find_part_ato(mpn)
            names = pad_names(ato) if ato else known.get(mod, {})
        attrs = []
        for key, col in ATTR_KEYS:
            v = r["addr"] if col is None else row.get(col, "")
            if v:
                attrs.append(f'{key}="{v}"')
        conns = []
        for pad, net in sorted(r["pads"].items(), key=lambda kv: (len(kv[0]), kv[0])):
            if not pad:  # unnamed mechanical pad (shield tab)
                continue
            pin = ident(names.get(pad, f"pad_{pad}"))
            if net:
                nets.add(net)
            conns.append((pin, pad, net))
        if not k:
            stubs.setdefault(mod, (mpn, ato, sorted({c[0] for c in conns})))
        instances.append((r, mod, k, attrs, conns))

    # Nets: group name[i] into vectors.
    vec = defaultdict(set)
    scalar = []
    for n in sorted(nets):
        m = re.fullmatch(r"(.+)\[(\d+)\]", n)
        if m:
            vec[ident(m[1])].add(int(m[2]))
        else:
            scalar.append(n)

    def ref(net):
        return bit(net) or ""

    def pull_note(n):
        return ", ".join(f"pull-{d} {r}" for d, r in pulls[n])

    L = [HEADER + "module wee2_top;"]
    for v, idx in sorted(vec.items()):
        L.append(f"  wire [{max(idx)}:{min(idx)}] {v};")
    for n in scalar:
        L.append(f"  wire {ident(n)};")
    L.append("")
    L.append("  // The rails, and the pull resistors' effect.")
    if "gnd" in nets:
        L.append("  assign gnd = 1'b0;")
    if "vcc" in nets:
        L.append("  assign vcc = 1'b1;")
    for n in sorted(pulls, key=lambda n: (re.sub(r"\[\d+\]", "", n), int((re.findall(r"\d+", n) or [0])[-1]) if "[" in n else 0)):
        if n not in nets:
            continue
        val = "1'b1" if pulls[n][0][0] == "up" else "1'b0"
        L.append(f"  assign (weak0, weak1) {ref(n)} = {val};  // {pull_note(n)}")
    for r, mod, k, attrs, conns in instances:
        L.append("")
        L.append(f"  (* {', '.join(attrs)} *)")
        if k:
            L.append(f"  {mod} {r['ref']} (" + ", ".join(
                f'(* pad="{pad}" *) .{pin}({ref(net)})' for pin, pad, net in conns) + ");")
            continue
        L.append(f"  {mod} {ident(r['ref'])} (")
        last = len(conns) - 1
        for i, (pin, pad, net) in enumerate(conns):
            sep = "" if i == last else ","
            L.append(f'    (* pad="{pad}" *) .{pin:<10}({ref(net)}){sep}')
        L.append("  );")
    L.append("endmodule")
    top = OUT / "wee2_top.sv"
    top.write_text("\n".join(L) + "\n")

    written = []
    OUT.joinpath("parts").mkdir(parents=True, exist_ok=True)
    for mod, (mpn, ato, pins) in stubs.items():
        p = OUT / "parts" / f"{mod}.sv"
        if p.exists():
            continue
        src = ato.relative_to(ROOT) if ato else "pin names not found: pads used"
        body = ["`timescale 1ns/1ps", f"// {mpn} ({src})", "// TODO: set port directions and add behaviour.",
                f"module {mod} ("]
        body.append(",\n".join(f"  inout wire {pin}" for pin in pins))
        body += [");", "endmodule"]
        p.write_text("\n".join(body) + "\n")
        written.append(p.name)

    print(f"{len(instances)} parts, {len(nets)} nets -> {top}")
    print(f"new stubs: {', '.join(written) or 'none'}")


def main() -> None:
    args = sys.argv[1:]
    if args == ["--check"]:
        sys.exit(check())
    if args == ["--import"]:
        return write()
    sys.exit(__doc__)


if __name__ == "__main__":
    main()
